// Per-operator P/N-plane logic (inputs are already the difference-view planes of the operands).
// Used only to count 2-input gates per operator.  Outputs: {N,P}.
module op_syn (input pa,na,pb,nb, output [1:0] o); wire sp=pa|pb, sn=na|nb; assign o={sn&~sp, sp&~sn}; endmodule
module op_dif (input pa,na,pb,nb, output [1:0] o); wire dp=pa|nb, dn=na|pb; assign o={dn&~dp, dp&~dn}; endmodule
module op_or  (input pa,na,pb,nb, output [1:0] o); assign o={1'b0, (pa|pb)^(na|nb)}; endmodule
module op_xor (input pa,na,pb,nb, output [1:0] o); assign o={1'b0, (pa^pb)|(na^nb)}; endmodule
module op_and (input pa,na,pb,nb, output [1:0] o); assign o={(pa&nb)|(na&pb), (pa&pb)|(na&nb)}; endmodule
module op_not (input pa,na,pb,nb, output [1:0] o); assign o={1'b0, ~pb}; endmodule
module op_ant (input pa,na,pb,nb, output [1:0] o); assign o={pb,nb}; endmodule
module pn_one (input [1:0] a, output [1:0] o); assign o={~a[0]&a[1], a[0]&~a[1]}; endmodule
