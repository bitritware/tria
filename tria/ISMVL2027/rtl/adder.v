// Ripple adders for the gate-count comparison (2-input gates only).
// Trit values are carried as {N,P} planes (P: d=+1, N: d=-1); inputs are raw BID chains X,Y (all four states per digit).
// Chai operators written as functions of {n,p} pairs; SUM/CRY are the compositions of the paper (Sect. arithmetic).
module chai_fn_pkg_dummy; endmodule

module add_chai #(parameter N = 9) (
  input  [N-1:0] ax, ay, bx, by,          // raw operand chains
  output [N-1:0] sp, sn,                  // result digits as planes (P,N)
  output         cp, cn);                 // carry-out digit (P,N)
  function [1:0] syn(input [1:0] a, input [1:0] b);   // {n,p}
    reg sp_, sn_; begin sp_ = a[0]|b[0]; sn_ = a[1]|b[1]; syn = {sn_&~sp_, sp_&~sn_}; end endfunction
  function [1:0] dif(input [1:0] a, input [1:0] b);
    reg dp, dn; begin dp = a[0]|b[1]; dn = a[1]|b[0]; dif = {dn&~dp, dp&~dn}; end endfunction
  function [1:0] xr(input [1:0] a, input [1:0] b);    // Chai XOR: phi(a-b), output in {0,1}
    xr = {1'b0, (a[0]^b[0])|(a[1]^b[1])}; endfunction
  function [1:0] an(input [1:0] a, input [1:0] b);    // Chai AND = product
    an = {(a[0]&b[1])|(a[1]&b[0]), (a[0]&b[0])|(a[1]&b[1])}; endfunction
  function [1:0] sum3(input [1:0] a, input [1:0] b);
    sum3 = an(syn(a,b), dif(xr(a,b), an(a,b))); endfunction
  function [1:0] cry3(input [1:0] a, input [1:0] b);
    cry3 = syn(b, dif(a, syn(a,b))); endfunction
  wire [N:0] cpl, cnl;                    // carry into digit i
  assign cpl[0] = 1'b0; assign cnl[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : d
    wire [1:0] a = {~ax[i] & ay[i], ax[i] & ~ay[i]};      // {N,P}
    wire [1:0] b = {~bx[i] & by[i], bx[i] & ~by[i]};
    wire [1:0] c = {cnl[i], cpl[i]};
    wire [1:0] s1 = sum3(a,b), c1 = cry3(a,b);
    wire [1:0] s  = sum3(s1,c), c2 = cry3(s1,c);
    wire [1:0] co = syn(c1,c2);
    assign sp[i] = s[0]; assign sn[i] = s[1];
    assign cpl[i+1] = co[0]; assign cnl[i+1] = co[1];
  end endgenerate
  assign cp = cpl[N]; assign cn = cnl[N];
endmodule

module add_bin #(parameter N = 15) (input [N-1:0] a, b, output [N-1:0] s, output co);
  wire [N:0] c; assign c[0] = 1'b0;
  genvar i;
  generate for (i = 0; i < N; i = i + 1) begin : f
    wire t = a[i] ^ b[i];
    assign s[i] = t ^ c[i];
    assign c[i+1] = (a[i] & b[i]) | (c[i] & t);
  end endgenerate
  assign co = c[N];
endmodule

// Matched alternative to tria_add: the SUM/CRY adder for the balanced-ternary mode and two binary adders for the binary mode,
// with the same ports as tria_add and the same Z_ctrl result selection.
module add_chai_dual #(parameter N = 9) (
  input z, input [N-1:0] ax, ay, bx, by,
  output [N-1:0] sx, sy, output cx, cy);
  wire [N-1:0] sp, sn;  wire cp, cn;
  add_chai #(.N(N)) t (.ax(ax), .ay(ay), .bx(bx), .by(by), .sp(sp), .sn(sn), .cp(cp), .cn(cn));
  wire [N-1:0] bxs, bys;  wire bxc, byc;
  add_bin #(.N(N)) px (.a(ax), .b(bx), .s(bxs), .co(bxc));
  add_bin #(.N(N)) py (.a(ay), .b(by), .s(bys), .co(byc));
  assign sx = z ? sp : bxs;  assign sy = z ? sn : bys;
  assign cx = z ? cp : bxc;  assign cy = z ? cn : byc;
endmodule
