// Testbench : optimal setup time of the TSPC D flip-flop, found by dichotomy
//
// For two back-to-back flip-flops : Tclk > Tprop + Tcomb + Tsetup
// => the setup time to publish is the one that MINIMIZES  F = Tprop + Tsetup
//
//   Tsetup = D rising 50% -> CK rising 50%   (measured by the board : setup_meas)
//   Tprop  = CK rising 50% -> Q rising 50%   (measured by the board : cell_rise)
//
// The controlled variable is clk_delay_val (delay of the CK edge w.r.t. D).
// F(clk_delay) is unimodal : huge / capture failure for small delays,
// then increasing ~linearly for large delays.
//
// Dichotomy on the sign of the slope of F :
//   mid = (lo+hi)/2 ; evaluate F(mid) and F(mid+DELTA)
//   - capture failed at mid          -> minimum is on the right : lo = mid
//   - F(mid+DELTA) <  F(mid)          -> minimum is on the right : lo = mid
//   - otherwise                       -> minimum is on the left  : hi = mid
//   stop when hi-lo <= PRECISION (0.5 ps)
//
// FULL_GRID = 0 : single point (CK slope 100ps, load 11fF) to validate
// FULL_GRID = 1 : all CK slopes x all loads

`timescale 1ns/100fs

module testbench;

parameter real digital_tick    = 10  ;    // (ns)

// ---- user settings ----
localparam int  FULL_GRID   = 0 ;          // 0 : single point, 1 : full grid
localparam real DIN_TT      = 100.0e-12 ;  // D transition time (s)
localparam real SEARCH_MIN  = 0.0 ;        // clk_delay search interval (s)
localparam real SEARCH_MAX  = 200.0e-12 ;
localparam real PRECISION   = 0.5e-12 ;    // stop criterion (s)
localparam real DELTA       = 0.25e-12 ;   // step used to get the slope sign (s)

// Logical signals
logic  din                ;
logic  clk                ;
wire   dout               ;
// Real signals to the board
real load_capacitor_val ;
real din_tt_val         ;
real clk_tt_val         ;
real din_delay_val      ;
real clk_delay_val      ;
// Real signals from the board
real cell_rise          ;
real setup_meas         ;

board bdut(
                          .din_logic(din),
                          .clk_logic(clk),
                          .dout_electrical(dout),
                          .din_tt_val(din_tt_val),
                          .clk_tt_val(clk_tt_val),
                          .din_delay_val(din_delay_val),
                          .clk_delay_val(clk_delay_val),
                          .load_capacitor_val(load_capacitor_val),
                          .cell_rise(cell_rise),
                          .setup_meas(setup_meas)
                          ) ;

localparam NBSLOPES = 7 ;
localparam NBCAPA = 7 ;
localparam real slope_values[0:NBSLOPES-1] = '{0.001,0.015,0.03,0.045,0.06,0.08,0.10} ; // ns (CK)
localparam real capa_values[0:NBCAPA-1] = '{0.02,1.25,2.5,5,11,21,42}; // fF

string outfilename ;
int outfile ;
integer STDERR = 32'h8000_0002;
int nb_eval ;

// ------------------------------------------------------------------
// One electrical experiment for a given CK delay.
// Returns ok=0 if the flip-flop did not capture D=1.
// ------------------------------------------------------------------
task automatic eval_point(input real dly,
                          output bit ok, output real tprop, output real tsetup, output real f);
   clk_delay_val = dly ;
   clk = 1'b0 ;            // clk and d to 0
   din = 1'b0 ;
   #(digital_tick) ;
   clk = 1'b1 ;            // store 0 in the flip-flop
   #(digital_tick) ;
   clk = 1'b0 ;
   #(digital_tick) ;
   din = 1'b1 ;            // D and CK rise together (CK delayed by dly)
   clk = 1'b1 ;
   #(digital_tick) ;
   nb_eval++ ;
   if (dout === 1'b1) begin
      ok     = 1 ;
      tprop  = cell_rise ;
      tsetup = setup_meas ;
      f      = tprop + tsetup ;
   end
   else begin
      ok     = 0 ;
      tprop  = -1.0 ;
      tsetup = -1.0 ;
      f      = 1.0 ;       // 1 s : "infinite"
   end
endtask

initial
begin:simu
   int slope_index, capa_index ;
   int s_first, s_last, c_first, c_last ;
   real lo, hi, mid ;
   bit  ok1, ok2, okf ;
   real tp1, ts1, f1, tp2, ts2, f2, tpf, tsf, ff ;

   din_tt_val    = DIN_TT ;
   din_delay_val = 0.0 ;
   clk_delay_val = 0.0 ;

   if (FULL_GRID) begin s_first = 0; s_last = NBSLOPES-1; c_first = 0; c_last = NBCAPA-1; end
   else           begin s_first = 6; s_last = 6;          c_first = 4; c_last = 4;        end

   $swrite(outfilename,"results/TSPCFF_setup_opt.dat") ;
   outfile = $fopen(outfilename,"w") ;
   $fwrite(outfile,"clk_slope(ns) ldcap(ff) tsetup(ns) tprop(ns) tsetup+tprop(ns) evals\n");

   din = 1'b0 ;
   clk = 1'b0 ;

   for(slope_index=s_first; slope_index<=s_last; slope_index++)
   begin
     #(digital_tick) ;
     clk_tt_val = slope_values[slope_index]*1.0e-9 ;

     for(capa_index=c_first; capa_index<=c_last; capa_index++)
     begin
       load_capacitor_val = capa_values[capa_index]*1.0e-15 ;
       nb_eval = 0 ;
       lo = SEARCH_MIN ;
       hi = SEARCH_MAX ;

       // ---------------- dichotomy ----------------
       while ((hi - lo) > PRECISION) begin
         mid = (lo + hi) / 2.0 ;
         eval_point(mid, ok1, tp1, ts1, f1) ;
         if (!ok1) begin
           lo = mid ;                       // capture failed : go right
         end
         else begin
           eval_point(mid + DELTA, ok2, tp2, ts2, f2) ;
           if (ok2 && (f2 < f1)) lo = mid ; // F still decreasing : go right
           else                  hi = mid ; // F increasing : go left
         end
       end

       // final evaluation at the centre of the last interval
       eval_point((lo + hi) / 2.0, okf, tpf, tsf, ff) ;
       if (!okf) eval_point(hi, okf, tpf, tsf, ff) ;

       if (okf) begin
         $fwrite(outfile,"%010.6f %010.6f %010.6f %010.6f %010.6f %0d\n",
                 slope_values[slope_index], capa_values[capa_index],
                 tsf/1.0e-9, tpf/1.0e-9, ff/1.0e-9, nb_eval) ;
         $display("CK slope %0.3f ns, load %0.2f fF : Tsetup = %0.2f ps, Tprop = %0.2f ps, Tsetup+Tprop = %0.2f ps (%0d simulations)",
                 slope_values[slope_index], capa_values[capa_index],
                 tsf/1.0e-12, tpf/1.0e-12, ff/1.0e-12, nb_eval) ;
       end
       else begin
         $fdisplay(STDERR,"\033[91m testbench: no valid capture found for CK slope %0.3f ns, load %0.2f fF \033[0m",
                   slope_values[slope_index], capa_values[capa_index]) ;
         $fwrite(outfile,"%010.6f %010.6f %010.6f %010.6f %010.6f %0d\n",
                 slope_values[slope_index], capa_values[capa_index], -1.0, -1.0, -1.0, nb_eval) ;
       end
       $fflush(outfile) ;
     end
   end
   $fclose(outfile) ;
   $stop ;
end

endmodule
