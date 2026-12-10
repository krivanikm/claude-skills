---
name: fpga-dev
description: Guides FPGA and HDL work with open tools. Writes Verilog or SystemVerilog, lints with Verilator, simulates self-checking testbenches with Icarus Verilog or Verilator and GTKWave, synthesizes with Yosys, places and routes with nextpnr (ice40, ecp5, Gowin/Tang Nano) and programs with openFPGALoader. Reads timing reports and avoids common pitfalls such as latches and clock-domain crossings. Use when the user says "simulate this module", "write a testbench", "synthesize for Tang Nano", "nextpnr error", "flash the FPGA", "check timing", "Fmax" or "why is there a latch".
---

# FPGA development

Test before you synthesize: lint, simulate, then build. Use `scripts/sim.sh` for the simulation step.

## Safety rules
- Never program a board without confirming the target board and bitstream file with the user.
- Prefer SRAM load (`openFPGALoader <bitstream>`) over writing flash (`-f`) while the design is untested.
- Do not edit generated files in `build/`; change sources or constraints and rebuild.
- Check pin voltage and direction in the constraints file before connecting external hardware.
- Do not commit bitstreams or `build/` unless the user asks.

## Procedure

### 1. Check tools
```bash
for t in verilator iverilog vvp yosys nextpnr-ice40 nextpnr-ecp5 nextpnr-himbaechel openFPGALoader gtkwave; do
  command -v $t >/dev/null && echo "ok $t" || echo "missing $t"
done
```
Report missing tools and continue with what is available.

### 2. Layout
```
rtl/        design sources
tb/         testbenches
constraints/ board.pcf | board.lpf | board.cst
build/      generated files, git-ignored
Makefile
```

### 3. Lint first
```bash
verilator --lint-only -Wall -Wno-DECLFILENAME rtl/*.v
```
Fix every warning that is not a deliberate choice. Treat `LATCH`, `WIDTH`, `MULTIDRIVEN`, `CASEINCOMPLETE` and `UNOPTFLAT` as bugs.

### 4. Write a self-checking testbench before the design is trusted
Rules for the testbench:
- Generate the clock and reset inside it, compare outputs to expected values, count errors.
- Print exactly one `PASS` or `FAIL` marker at the end so scripts can read the result.
- Always end with `$finish`, and add a watchdog so a hang cannot run forever.

```verilog
`timescale 1ns/1ps
module counter_tb;
  reg clk = 0;
  reg rst = 1;
  wire [3:0] count;
  integer errors = 0;
  integer expected = 0;

  counter dut(.clk(clk), .rst(rst), .count(count));

  always #5 clk = ~clk;

  initial begin
    $dumpfile("build/counter.vcd");
    $dumpvars(0, counter_tb);
    repeat (2) @(posedge clk);
    rst <= 0;
    repeat (20) begin
      @(posedge clk);
      #1;
      expected = (expected + 1) % 16;
      if (count !== expected[3:0]) begin
        errors = errors + 1;
        $display("ERROR t=%0t count=%0d expected=%0d", $time, count, expected);
      end
    end
    if (errors == 0) $display("PASS"); else $display("FAIL errors=%0d", errors);
    $finish;
  end

  initial begin
    #100000;
    $display("FAIL timeout");
    $finish;
  end
endmodule
```

### 5. Simulate
```bash
mkdir -p build
bash scripts/sim.sh tb/counter_tb.v rtl/counter.v
gtkwave build/counter.vcd
```
`sim.sh` compiles with `iverilog -g2012`, runs `vvp` under a timeout (`SIM_TIMEOUT`, default 60 s) and prints `PASS` or `FAIL` from the `$display` markers; its exit code is 0 only on PASS. Use GTKWave only when a human is present; otherwise inspect the printed errors.

Verilator alternative for speed or SystemVerilog features:
```bash
verilator --binary --trace -Wall --top-module counter_tb tb/counter_tb.v rtl/counter.v
./obj_dir/Vcounter_tb
```

### 6. cocotb option
Use it when stimulus is easier in Python.
```bash
pip install cocotb
make SIM=icarus
```
Minimal test:
```python
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge

@cocotb.test()
async def counts_up(dut):
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    dut.rst.value = 1
    await RisingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    assert dut.count.value == 1
```

### 7. Synthesize, place and route, program
Pick the family; the flow is Yosys, nextpnr, pack, load.

iCE40 (iCEBreaker, HX8K):
```bash
yosys -p "read_verilog rtl/top.v; synth_ice40 -top top -json build/top.json" -l build/yosys.log
nextpnr-ice40 --up5k --package sg48 --json build/top.json --pcf constraints/board.pcf --asc build/top.asc --freq 12
icepack build/top.asc build/top.bin
openFPGALoader -b ice40_generic build/top.bin
```
ECP5 (ULX3S, Colorlight):
```bash
yosys -p "read_verilog rtl/top.v; synth_ecp5 -top top -json build/top.json"
nextpnr-ecp5 --85k --package CABGA381 --json build/top.json --lpf constraints/board.lpf --textcfg build/top.cfg --freq 25
ecppack build/top.cfg build/top.bit
openFPGALoader -b ulx3s build/top.bit
```
Gowin (Tang Nano 9K, 20K) with Apicula:
```bash
yosys -p "read_verilog rtl/top.v; synth_gowin -top top -json build/top.json"
nextpnr-himbaechel --json build/top.json --write build/top_pnr.json --device GW1NR-LV9QN88PC6/I5 --vopt family=GW1N-9C --vopt cst=constraints/board.cst
gowin_pack -d GW1N-9C -o build/top.fs build/top_pnr.json
openFPGALoader -b tangnano9k build/top.fs
```
Check the exact device string for the board in the Apicula or nextpnr documentation. Flash write: add `-f`.

### 8. Constraints
- iCE40 `.pcf`: `set_io clk 35`
- ECP5 `.lpf`: `LOCATE COMP "clk" SITE "G2"; IOBUF PORT "clk" IO_TYPE=LVCMOS33;`
- Gowin `.cst`: `IO_LOC "clk" 52; IO_PORT "clk" IO_TYPE=LVCMOS33 PULL_MODE=UP;`
Every top-level port needs a pin. An unconstrained pin gets a random one and nextpnr warns.

### 9. Read the timing report
In the nextpnr output find:
```
Info: Max frequency for clock 'clk': 87.43 MHz (PASS at 12.00 MHz)
```
- `PASS` means the target `--freq` was met; `FAIL` means the critical path is too slow.
- Open the critical path listing, find the longest combinational chain, and pipeline it or reduce logic depth.
- Also read utilization (LUTs, BRAM, DSP) and the Yosys `stat` output.

### 10. Pitfalls checklist
- **Latches:** every `always @*` branch must assign every output; add a default assignment at the top.
- **Blocking vs non-blocking:** use `<=` in clocked blocks and `=` in combinational blocks; never mix on one signal.
- **Clock-domain crossing:** pass single bits through a two-flop synchronizer; pass buses with a handshake or an asynchronous FIFO.
- **Reset:** pick one strategy (synchronous or asynchronous assert with synchronous release) and apply it everywhere; reset external-facing registers at least.
- **Inferred BRAM:** write memories as a `reg` array with one registered read and write in a clocked block; asynchronous reads become LUT RAM.
- **Width mismatches:** size literals explicitly (`4'd1`) to avoid silent truncation.
- **Initial values:** `initial` assignments synthesize on FPGAs but not reliably in ASIC flows.
- **Unconnected inputs and external buttons:** debounce and synchronize them.

### 11. Vendor tools alternative
Use them for parts without open support. Run in batch mode, not in the GUI.
```bash
vivado -mode batch -source build.tcl
quartus_sh --flow compile project
gw_sh build.tcl
```
Keep the TCL script in the repository and the generated project in `build/`.

## Output format
Report briefly:
1. Lint result (warnings fixed or accepted).
2. Simulation result from `sim.sh`: PASS or FAIL with the first error lines.
3. Synthesis utilization and Fmax versus target.
4. Bitstream path and whether the board was programmed (SRAM or flash).
5. For failures: cause and the exact command or code change that fixes it.
