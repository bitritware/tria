// The dual-adder digit of tria_add.v cut after each stage, for the cost breakdown.
// M=0: two binary full adders; M=1: + combine; M=2: + translate (Zctrl fixed 1); M=3: + Zctrl selection (the full digit).
module stage_digit #(parameter M = 3) (input z, input A, B, C, a, b, c, output G, S, g, s);
  wire G0 = (A & B) | (A & C) | (B & C), S0 = A ^ B ^ C;
  wire g0 = (a & b) | (a & c) | (b & c), s0 = a ^ b ^ c;
  wire Gc = G0 & ~g0, gc = g0 & ~G0, Sc = S0 & ~s0, sc = s0 & ~S0;
  wire G1 = Gc ? (Gc ^ sc) : Gc;
  wire S1 = Gc ? (Gc & sc) : (gc ? (gc ^ sc ^ Sc) : Sc);
  wire g1 = Gc ? gc : (gc ? (gc ^ Sc) : gc);
  wire s1 = Gc ? (Gc ^ Sc ^ sc) : (gc ? (gc & Sc) : sc);
  generate
    if (M == 0)      begin assign {G, S, g, s} = {G0, S0, g0, s0}; end
    else if (M == 1) begin assign {G, S, g, s} = {Gc, Sc, gc, sc}; end
    else if (M == 2) begin assign {G, S, g, s} = {G1, S1, g1, s1}; end
    else             begin assign G = z ? G1 : G0; assign S = z ? S1 : S0; assign g = z ? g1 : g0; assign s = z ? s1 : s0; end
  endgenerate
endmodule

module tria_stages #(parameter M = 3, N = 9) (input z, input [N-1:0] ax, ay, bx, by,
                                              output [N-1:0] sx, sy, output cx, cy);
  wire [N:0] G, g;  assign G[0] = 1'b0;  assign g[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : d
    stage_digit #(.M(M)) u (.z(z), .A(ax[i]), .B(bx[i]), .C(G[i]), .a(ay[i]), .b(by[i]), .c(g[i]),
                            .G(G[i+1]), .S(sx[i]), .g(g[i+1]), .s(sy[i]));
  end endgenerate
  assign cx = G[N];  assign cy = g[N];
endmodule
