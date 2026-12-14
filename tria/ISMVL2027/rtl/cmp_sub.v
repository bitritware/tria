// v0.5 comparison / subtraction netlists.  BID code = 0b[y x];  a raw word is N BIDs, bit 2i = x_i, bit 2i+1 = y_i.
// Relation output = R8 mask [L,M,R] = {lt,eq,gt} (3 bits, one-hot for a comparison): LT=100, EQ=010, GT=001.
// It is a predicate mask, not a BID code and not a decoding of any input code.
// All chains are ripple (LSB -> MSB), the most significant differing position dominates.
module rel_chain #(parameter N=8) (input [N-1:0] gti, input [N-1:0] lti, output gt, output lt, output eq);
  wire [N:0] g, l;
  assign g[0] = 1'b0;  assign l[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : s
    assign g[i+1] = gti[i] | (~lti[i] & g[i]);
    assign l[i+1] = lti[i] | (~gti[i] & l[i]);
  end endgenerate
  assign gt = g[N];  assign lt = l[N];  assign eq = ~(g[N] | l[N]);
endmodule

// binary compare of two N-bit words.  SG=0 unsigned (.U), SG=1 two's complement (.S): flip both MSBs.
module cmp_bin #(parameter N=8, parameter SG=0) (input [N-1:0] a, input [N-1:0] b, output [2:0] rel);
  wire [N-1:0] aa = (SG != 0) ? (a ^ ({1'b1, {(N-1){1'b0}}})) : a;
  wire [N-1:0] bb = (SG != 0) ? (b ^ ({1'b1, {(N-1){1'b0}}})) : b;
  wire gt, lt, eq;
  rel_chain #(N) c(aa & ~bb, ~aa & bb, gt, lt, eq);
  assign rel = {lt, eq, gt};
endmodule

// CMP3 (coupled): N balanced-ternary digits, each a raw BID; digit d = x - y, raw 11 reads as 0.
module cmp3 #(parameter N=9) (input [2*N-1:0] A, input [2*N-1:0] B, output [2:0] rel);
  wire [N-1:0] gti, lti;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : d
    wire pa =  A[2*i] & ~A[2*i+1], na = ~A[2*i] & A[2*i+1];
    wire pb =  B[2*i] & ~B[2*i+1], nb = ~B[2*i] & B[2*i+1];
    assign gti[i] = (pa & ~pb) | (nb & ~na);
    assign lti[i] = (pb & ~pa) | (na & ~nb);
  end endgenerate
  wire gt, lt, eq;
  rel_chain #(N) c(gti, lti, gt, lt, eq);
  assign rel = {lt, eq, gt};
endmodule

// CMP (decoupled): the X chains and the Y chains of two registers compared independently.
module cmp_d #(parameter N=8, parameter SG=0) (input [2*N-1:0] A, input [2*N-1:0] B, output [2:0] relx, output [2:0] rely);
  wire [N-1:0] ax, ay, bx, by;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : u
    assign ax[i] = A[2*i];  assign ay[i] = A[2*i+1];
    assign bx[i] = B[2*i];  assign by[i] = B[2*i+1];
  end endgenerate
  cmp_bin #(N, SG) cx(ax, bx, relx);
  cmp_bin #(N, SG) cy(ay, by, rely);
endmodule

// SUB (decoupled): per-chain A - B mod 2^N with borrow out.
module sub_bin #(parameter N=8) (input [N-1:0] a, input [N-1:0] b, output [N-1:0] d, output bo);
  wire [N:0] br;  assign br[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : s
    assign d[i]    = a[i] ^ b[i] ^ br[i];
    assign br[i+1] = (~a[i] & b[i]) | (~(a[i] ^ b[i]) & br[i]);
  end endgenerate
  assign bo = br[N];
endmodule

module sub_d #(parameter N=8) (input [2*N-1:0] A, input [2*N-1:0] B, output [2*N-1:0] D, output box, output boy);
  wire [N-1:0] ax, ay, bx, by, dx, dy;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : u
    assign ax[i] = A[2*i];  assign ay[i] = A[2*i+1];
    assign bx[i] = B[2*i];  assign by[i] = B[2*i+1];
    assign D[2*i] = dx[i];  assign D[2*i+1] = dy[i];
  end endgenerate
  sub_bin #(N) sx(ax, bx, dx, box);
  sub_bin #(N) sy(ay, by, dy, boy);
endmodule

// ---------- D-mode ADD / SUB, route B: two ordinary binary adders on the chains, difference translation of the result.
// X chains: A.x + B.x -> (sx, carries cx);  Y chains: A.y + B.y -> (sy, cy).  In 3^i weights  X3(A)+X3(B) = S3 - C3 with C_i = carry out of bit i.
// Result: S word (N+1 digits, digit i = BID(sx_i, sy_i)) and carry word C (N digits, digit i = BID(cy_i, cx_i)):  V(S) + V(C) = V(A) + V(B).
// SUBF=1: B's chains are exchanged first (ANT), i.e. V(A) - V(B).
module add_dual #(parameter N=4, parameter SUBF=0) (input [2*N-1:0] A, input [2*N-1:0] B, output [2*N+1:0] S, output [2*N-1:0] C);
  wire [N-1:0] ax, ay, bx, by, bxx, byy;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : u
    assign ax[i] = A[2*i];  assign ay[i] = A[2*i+1];
    assign bx[i] = B[2*i];  assign by[i] = B[2*i+1];
  end endgenerate
  assign bxx = (SUBF != 0) ? by : bx;
  assign byy = (SUBF != 0) ? bx : by;
  wire [N:0] cx, cy;   // cx[i+1] = carry out of bit i
  wire [N:0] sx, sy;
  assign cx[0] = 1'b0;  assign cy[0] = 1'b0;
  generate for (i = 0; i < N; i = i + 1) begin : a
    assign sx[i]   = ax[i] ^ bxx[i] ^ cx[i];
    assign cx[i+1] = (ax[i] & bxx[i]) | (cx[i] & (ax[i] ^ bxx[i]));
    assign sy[i]   = ay[i] ^ byy[i] ^ cy[i];
    assign cy[i+1] = (ay[i] & byy[i]) | (cy[i] & (ay[i] ^ byy[i]));
  end endgenerate
  assign sx[N] = cx[N];  assign sy[N] = cy[N];
  generate for (i = 0; i <= N; i = i + 1) begin : o
    assign S[2*i] = sx[i];  assign S[2*i+1] = sy[i];
  end endgenerate
  generate for (i = 0; i < N; i = i + 1) begin : q
    assign C[2*i] = cy[i+1];  assign C[2*i+1] = cx[i+1];
  end endgenerate
endmodule

// ---------- route A, one digit-parallel pass: S_i = SUM(a_i,b_i), C_i = CRY(a_i,b_i) on canonical difference planes {n,p}.
// value:  sum_i S_i 3^i + sum_i C_i 3^(i+1) = V(A) + V(B).
module sumcry_pass #(parameter N=4) (input [2*N-1:0] A, input [2*N-1:0] B, output [2*N-1:0] S, output [2*N-1:0] C);
  function [1:0] f_syn(input [1:0] a, input [1:0] b);
    reg p, n; begin p = a[0] | b[0]; n = a[1] | b[1]; f_syn = {n & ~p, p & ~n}; end endfunction
  function [1:0] f_dif(input [1:0] a, input [1:0] b);
    reg p, n; begin p = a[0] | b[1]; n = a[1] | b[0]; f_dif = {n & ~p, p & ~n}; end endfunction
  function [1:0] f_xor(input [1:0] a, input [1:0] b);
    begin f_xor = {1'b0, (a[0] ^ b[0]) | (a[1] ^ b[1])}; end endfunction
  function [1:0] f_and(input [1:0] a, input [1:0] b);
    begin f_and = {(a[0] & b[1]) | (a[1] & b[0]), (a[0] & b[0]) | (a[1] & b[1])}; end endfunction
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : d
    wire [1:0] a = {~A[2*i] & A[2*i+1], A[2*i] & ~A[2*i+1]};     // {n,p}
    wire [1:0] b = {~B[2*i] & B[2*i+1], B[2*i] & ~B[2*i+1]};
    wire [1:0] sy = f_syn(a, b);
    wire [1:0] s  = f_and(sy, f_dif(f_xor(a, b), f_and(a, b)));
    wire [1:0] c  = f_syn(b, f_dif(a, sy));
    assign S[2*i] = s[0];  assign S[2*i+1] = s[1];
    assign C[2*i] = c[0];  assign C[2*i+1] = c[1];
  end endgenerate
endmodule
