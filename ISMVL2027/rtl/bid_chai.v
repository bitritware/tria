// BID / Chai relation operators on raw BID inputs.  BID code = 0b[y x].
// Difference-view planes:  P = x & ~y  (d=+1),  N = ~x & y  (d=-1).
// P/N is a lossy, non-writing projection (00 and 11 both give P=N=0).
// Only AND2/OR2/XOR2/NOT2 are used below.  Outputs are canonical BIDs {N,P}.
module pn_proj(input [1:0] a, output p, output n);
  assign p =  a[0] & ~a[1];
  assign n = ~a[0] &  a[1];
endmodule

module chai_ops(input [1:0] a, input [1:0] b,
                output [1:0] syn, dif, orr, xorr, andd, nott, ant);
  wire pa,na,pb,nb;
  pn_proj ua(a,pa,na);
  pn_proj ub(b,pb,nb);
  wire sp = pa | pb, sn = na | nb;          // shared by SYN/OR
  wire dp = pa | nb, dn = na | pb;          // shared by DIF
  assign syn  = { sn & ~sp, sp & ~sn };     // {N,P}
  assign dif  = { dn & ~dp, dp & ~dn };
  assign orr  = { 1'b0, sp ^ sn };
  assign xorr = { 1'b0, (pa ^ pb) | (na ^ nb) };
  assign andd = { (pa & nb) | (na & pb), (pa & pb) | (na & nb) };
  assign nott = { 1'b0, ~pb };              // NOT(b) = DIF(+1,b), range {0,1}
  assign ant  = { pb, nb };                 // swap planes
endmodule

// XY3: eight masks over (T,O,I); canonical candidate input val={N,P}.
module xy3(input [1:0] val, input [2:0] id, output reg o);
  wire x = val[0], y = val[1];
  always @* case (id)
    3'd0: o = 1'b0;
    3'd1: o = x;
    3'd2: o = ~(x | y);
    3'd3: o = ~y;
    3'd4: o = y;
    3'd5: o = x | y;
    3'd6: o = ~x;
    default: o = 1'b1;
  endcase
endmodule

module g3(input [1:0] val, input [5:0] pair, output [1:0] r);   // pair={xid,yid}
  wire bx, by;
  xy3 ux(val, pair[5:3], bx);
  xy3 uy(val, pair[2:0], by);
  assign r = (bx & ~by) ? 2'b01 : (~bx & by) ? 2'b10 : 2'b00;
endmodule

// row decode: three raw BID digits (weights 9,3,1 from high to low), 11 -> 0
module row2pair(input [5:0] t, output reg [5:0] pair);
  function signed [5:0] dg(input [1:0] s, input signed [5:0] w);
    dg = (s == 2'b01) ? w : (s == 2'b10) ? -w : 6'sd0;
  endfunction
  wire signed [5:0] g = dg(t[1:0],6'sd1) + dg(t[3:2],6'sd3) + dg(t[5:4],6'sd9);
  always @* case (g)
    -13: pair={3'd0,3'd7}; -12: pair={3'd0,3'd6}; -11: pair={3'd1,3'd6}; -10: pair={3'd0,3'd5};
    -9: pair={3'd0,3'd4}; -8: pair={3'd1,3'd4}; -7: pair={3'd2,3'd5}; -6: pair={3'd2,3'd4};
    -5: pair={3'd3,3'd4}; -4: pair={3'd0,3'd3}; -3: pair={3'd0,3'd2}; -2: pair={3'd1,3'd2};
    -1: pair={3'd0,3'd1};  0: pair={3'd0,3'd0};  1: pair={3'd1,3'd0};  2: pair={3'd2,3'd1};
     3: pair={3'd2,3'd0};  4: pair={3'd3,3'd0};  5: pair={3'd4,3'd3};  6: pair={3'd4,3'd2};
     7: pair={3'd5,3'd2};  8: pair={3'd4,3'd1};  9: pair={3'd4,3'd0}; 10: pair={3'd5,3'd0};
    11: pair={3'd6,3'd1}; 12: pair={3'd6,3'd0}; 13: pair={3'd7,3'd0};
    default: pair = 6'd0;
  endcase
endmodule

// C9 on RAW BID operands.  A selects the branch through the difference view:
//   S_T = ~Ax & Ay,  S_O = (~Ax&~Ay)|(Ax&Ay),  S_I = Ax & ~Ay   (one-hot for all four raw A)
// B enters G3 through its difference-view canonical code {N,P} (11 -> 00).
module c9_raw(input [17:0] t9, input [1:0] A, input [1:0] B, output [1:0] r);
  wire sT = ~A[0] &  A[1];
  wire sO = (~A[0] & ~A[1]) | (A[0] & A[1]);
  wire sI =  A[0] & ~A[1];
  wire pb, nb; pn_proj ub(B, pb, nb);
  wire [1:0] Bc = {nb, pb};
  wire [5:0] pT, pO, pI;
  row2pair dT(t9[17:12], pT);
  row2pair dO(t9[11:6],  pO);
  row2pair dI(t9[5:0],   pI);
  wire [1:0] rT, rO, rI;
  g3 gT(Bc, pT, rT);
  g3 gO(Bc, pO, rO);
  g3 gI(Bc, pI, rI);
  assign r = ({2{sT}} & rT) | ({2{sO}} & rO) | ({2{sI}} & rI);
endmodule
