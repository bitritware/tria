// v0.6: TRIA full adder following the patent's T full adder (specification, Figs. 2-3, Tables 11, 15, 19).
// One digit = two binary full adders (positive chain A,B,C -> G,S ; negative chain a,b,c -> g,s),
// then "combine" on the carries and on the sums, then the binary-to-ternary translation selected by XOR(G,g).
// z = Z_ctrl: z=0 -> the two binary adders are used as they are (two independent binary additions);
//             z=1 -> combine + translation are enabled, (G,g) is a balanced-ternary carry digit, (S,s) a sum digit.
module tria_digit (input z, input A, B, C, a, b, c, output G, S, g, s);
  wire G0 = (A & B) | (A & C) | (B & C);   wire S0 = A ^ B ^ C;     // positive-chain binary full adder
  wire g0 = (a & b) | (a & c) | (b & c);   wire s0 = a ^ b ^ c;     // negative-chain binary full adder
  wire Gc = G0 & ~g0, gc = g0 & ~G0;       // combine(G,g): when both are set they cancel
  wire Sc = S0 & ~s0, sc = s0 & ~S0;       // combine(S,s)
  // translation (specification Table 15): active only when exactly one carry is set
  wire tG = Gc, tg = gc;
  wire G1 = tG ? (Gc ^ sc) : Gc;
  wire S1 = tG ? (Gc & sc) : (tg ? (gc ^ sc ^ Sc) : Sc);
  wire g1 = tG ? gc        : (tg ? (gc ^ Sc) : gc);
  wire s1 = tG ? (Gc ^ Sc ^ sc) : (tg ? (gc & Sc) : sc);
  assign G = z ? G1 : G0;  assign S = z ? S1 : S0;
  assign g = z ? g1 : g0;  assign s = z ? s1 : s0;
endmodule

// N digits, ripple; operands are raw chains (x = positive chain, y = negative chain).
// SUBF=1 exchanges the chains of the second operand (subtraction by exchange, no complement).
module tria_add #(parameter N = 8, parameter SUBF = 0) (
  input z, input [N-1:0] ax, ay, bx, by,
  output [N-1:0] sx, sy, output cx, cy);
  wire [N-1:0] qx = (SUBF != 0) ? by : bx;
  wire [N-1:0] qy = (SUBF != 0) ? bx : by;
  wire [N:0] G, g;  assign G[0] = 1'b0;  assign g[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : d
    tria_digit u (.z(z), .A(ax[i]), .B(qx[i]), .C(G[i]), .a(ay[i]), .b(qy[i]), .c(g[i]),
                  .G(G[i+1]), .S(sx[i]), .g(g[i+1]), .s(sy[i]));
  end endgenerate
  assign cx = G[N];  assign cy = g[N];
endmodule
