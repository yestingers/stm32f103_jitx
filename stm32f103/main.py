"""Minimal STM32F103 board used to exercise the JITX design flow.

This deliberately omits user peripherals and external oscillators.  The board
contains only USB-C power input, 3.3 V regulation, the MCU support parts, and a
small SWD header.
"""

from jitx import Board, Design
from jitx.circuit import Circuit, Route
from jitx.controlpoint import RoutePoint
from jitx.constraints import (
    IsBoardEdge,
    IsCopper,
    IsTrace,
    Tag,
    design_constraint,
)
from jitx.copper import Pour
from jitx.net import Net, PortAttachment
from jitx.sample import SampleSubstrate
from jitx.shapes.composites import rectangle
from jitx.units import kohm, nF, uF
from jitxlib.parts import (
    Capacitor,
    CapacitorQuery,
    Part,
    Resistor,
    ResistorQuery,
)


class MinimumSystemCircuit(Circuit):
    """Power and debug support required to bring up the MCU."""

    class FiveVoltNet(Tag):
        pass

    class ThreeVoltThreeNet(Tag):
        pass

    class GroundNet(Tag):
        pass

    class DebugNet(Tag):
        pass

    def __init__(self):
        resistor_query = ResistorQuery(
            mounting="smd",
            case="0603",
            tolerance=0.01,
        )
        capacitor_query = CapacitorQuery(
            mounting="smd",
            case="0603",
            type="ceramic",
            tolerance=0.20,
            rated_voltage=10,
        )

        self.mcu = Part(mpn="STM32F103C8T6")
        self.usb_c = Part(mpn="TYPE-C-31-M-12")
        self.ldo = Part(mpn="XC6206P332MR-G")
        self.swd = Part(mpn="PZ254V-11-05P")

        # A USB-C sink must present Rd independently on CC1 and CC2.
        self.cc1_rd = Resistor(resistor_query, resistance=5.1 * kohm)
        self.cc2_rd = Resistor(resistor_query, resistance=5.1 * kohm)

        # BOOT0 low selects the user Flash after reset.
        self.boot0_pd = Resistor(resistor_query, resistance=10 * kohm)

        # XC6206 input/output stabilization.
        self.ldo_input = Capacitor(capacitor_query, capacitance=1 * uF)
        self.ldo_output = Capacitor(capacitor_query, capacitance=10 * uF)

        # One 100 nF capacitor per digital VDD pin.
        self.vdd_decoupling = [
            Capacitor(capacitor_query, capacitance=100 * nF) for _ in range(3)
        ]

        # The STM32F1 analog supply requires local 100 nF + 1 uF decoupling.
        self.vdda_100n = Capacitor(capacitor_query, capacitance=100 * nF)
        self.vdda_1u = Capacitor(capacitor_query, capacitance=1 * uF)

        # Repeatable, code-defined placement. Coordinates are in millimeters,
        # relative to the board center. Parts are grouped by current flow:
        # USB-C -> input capacitor/LDO -> output capacitor -> MCU -> SWD.
        self.usb_c.at(-13.5, 0.0)
        self.cc1_rd.at(-14.75, 4.9, rotate=180)
        self.cc2_rd.at(-11.75, 4.9, rotate=180)
        self.ldo.at(-7.5, 3.5)
        self.ldo_input.at(-8.75, 2.75)
        self.ldo_output.at(-5.75, 3.75)

        self.mcu.at(4.0, 0.0)

        # Each 100 nF capacitor sits immediately outside its VDD/VSS pair.
        self.vdd_decoupling[0].at(9.25, 2.25)  # VDD1/VSS1
        self.vdd_decoupling[1].at(0.75, 5.25, rotate=-90)  # VDD2/VSS2
        self.vdd_decoupling[2].at(-1.25, -2.25, rotate=180)  # VDD3/VSS3

        # VDDA capacitors are grouped at the analog supply pin.
        self.vdda_100n.at(5.75, -5.25, rotate=90)
        self.vdda_1u.at(5.75, -6.8, rotate=90)
        self.boot0_pd.at(-2.0, -0.75, rotate=-90)

        # The SWD header sits above the MCU with its signal pins aligned to
        # PA14/PA13. Pin order: SWCLK, SWDIO, GND, NRST, 3V3.
        self.swd.at(4.0, 10.0)

        # Through vias tie the top ground fill to the continuous bottom plane
        # around the connector, regulator, MCU, and debug header.
        self.ground_vias = [
            SampleSubstrate.THVia().at(-8.0, -2.5),
            SampleSubstrate.THVia().at(-5.0, 1.0),
            SampleSubstrate.THVia().at(-2.5, 0.5),
            SampleSubstrate.THVia().at(9.0, -8.0),
            SampleSubstrate.THVia().at(10.5, 0.0),
            SampleSubstrate.THVia().at(4.0, 8.0),
        ]

        # Explicit electrical junctions make the requested routing a tree.
        # Component pins are leaves; they are never reused as hidden branch
        # points for unrelated supply paths.
        self.vbus_nodes = {
            "entry": RoutePoint(layer=0).at(-9.5, 3.5),
        }
        self.vdd_nodes = {
            "source": RoutePoint(layer=0).at(-4.0, 4.5),
            "left": RoutePoint(layer=0).at(-2.5, -2.75),
            "top": RoutePoint(layer=0).at(-2.5, 6.8),
            "bottom": RoutePoint(layer=0).at(-2.5, -8.0),
            "right_bottom": RoutePoint(layer=0).at(10.5, -8.0),
            "right": RoutePoint(layer=0).at(10.5, 2.75),
            "swd": RoutePoint(layer=0).at(10.5, 8.5),
        }

        # Declare every electrical net explicitly and give it an unambiguous
        # name. This prevents a power plane from inheriting a pin name such as
        # "VSSA" in the Board UI and makes connectivity review deterministic.
        self.gnd = Net(
            [
                self.usb_c.GND0,
                self.usb_c.GND1,
                self.usb_c.GND2,
                self.usb_c.GND3,
                self.usb_c.SH0,
                self.usb_c.SH1,
                self.usb_c.SH2,
                self.usb_c.SH3,
                self.ldo.GND,
                self.mcu.VSS_1,
                self.mcu.VSS_2,
                self.mcu.VSS_3,
                self.mcu.VSSA,
                self.swd.p[3],
                self.cc1_rd.p2,
                self.cc2_rd.p2,
                self.boot0_pd.p2,
                self.ldo_input.p2,
                self.ldo_output.p2,
                self.vdda_100n.p2,
                self.vdda_1u.p2,
                self.vdd_decoupling[0].p2,
                self.vdd_decoupling[1].p2,
                self.vdd_decoupling[2].p2,
                self.ground_vias[0],
                self.ground_vias[1],
                self.ground_vias[2],
                self.ground_vias[3],
                self.ground_vias[4],
                self.ground_vias[5],
            ],
            name="GND",
        )

        self.vbus_5v = Net(
            [
                self.usb_c.VBUS0,
                self.usb_c.VBUS1,
                self.usb_c.VBUS2,
                self.usb_c.VBUS3,
                self.ldo.Vin,
                self.ldo_input.p1,
            ],
            name="VBUS_5V",
        )

        self.vdd_3v3 = Net(
            [
                self.ldo.Vout,
                self.mcu.VDD_1,
                self.mcu.VDD_2,
                self.mcu.VDD_3,
                self.mcu.VDDA,
                self.mcu.VBAT,
                self.swd.p[5],
                self.ldo_output.p1,
                self.vdda_100n.p1,
                self.vdda_1u.p1,
                self.vdd_decoupling[0].p1,
                self.vdd_decoupling[1].p1,
                self.vdd_decoupling[2].p1,
            ],
            name="VDD_3V3",
        )

        self.cc1 = Net([self.usb_c.CC1, self.cc1_rd.p1], name="USB_CC1")
        self.cc2 = Net([self.usb_c.CC2, self.cc2_rd.p1], name="USB_CC2")
        self.boot0 = Net([self.mcu.BOOT0, self.boot0_pd.p1], name="BOOT0")

        # Five-pin SWD header: SWCLK, SWDIO, GND, NRST, 3V3.
        self.swdio = Net([self.mcu.PA13, self.swd.p[2]], name="SWDIO")
        self.swclk = Net([self.mcu.PA14, self.swd.p[1]], name="SWCLK")
        self.nreset = Net([self.mcu.NRST, self.swd.p[4]], name="NRST")

        # RoutePoints need an explicit attachment to the logical net in JITX
        # 4.2. Their internal `.port` is then a legal physical route endpoint.
        self.route_point_attachments = [
            PortAttachment(self.ldo.Vin, self.vbus_nodes["entry"]),
            PortAttachment(self.ldo.Vout, self.vdd_nodes["source"]),
            PortAttachment(self.mcu.VDD_3, self.vdd_nodes["left"]),
            PortAttachment(self.mcu.VDD_2, self.vdd_nodes["top"]),
            PortAttachment(self.mcu.VBAT, self.vdd_nodes["bottom"]),
            PortAttachment(self.mcu.VDDA, self.vdd_nodes["right_bottom"]),
            PortAttachment(self.mcu.VDD_1, self.vdd_nodes["right"]),
            PortAttachment(self.swd.p[5], self.vdd_nodes["swd"]),
        ]

        # The connector is power-only; explicitly mark USB data/SBU pins as
        # intentionally unused rather than leaving their status ambiguous.
        for unused_usb_pin in (
            self.usb_c.DP1,
            self.usb_c.DN1,
            self.usb_c.DP2,
            self.usb_c.DN2,
            self.usb_c.SBU1,
            self.usb_c.SBU2,
        ):
            unused_usb_pin.no_connect()

        # Net tags drive the routing constraints below.
        self.FiveVoltNet().assign(self.vbus_5v)
        self.ThreeVoltThreeNet().assign(self.vdd_3v3)
        self.GroundNet().assign(self.gnd)
        self.DebugNet().assign(self.swdio, self.swclk, self.nreset)

        # Conservative rules within the educational two-layer substrate.
        self.signal_trace_rule = design_constraint(
            IsTrace, name="Default 0.20 mm signal traces"
        ).trace_width(0.20)
        self.three_volt_trace_rule = design_constraint(
            IsTrace & self.ThreeVoltThreeNet(), name="0.40 mm 3V3 traces"
        ).trace_width(0.40)
        self.five_volt_trace_rule = design_constraint(
            IsTrace & self.FiveVoltNet(), name="0.60 mm 5V traces"
        ).trace_width(0.60)
        self.copper_clearance_rule = design_constraint(
            IsCopper, IsCopper, name="0.20 mm copper clearance"
        ).clearance(0.20)
        self.debug_pair_clearance_rule = design_constraint(
            IsTrace & self.DebugNet(),
            IsTrace & self.DebugNet(),
            name="0.25 mm between debug traces",
        ).clearance(0.25)
        self.power_signal_clearance_rule = design_constraint(
            IsCopper & (self.FiveVoltNet() | self.ThreeVoltThreeNet()),
            IsCopper & self.DebugNet(),
            name="0.30 mm power-to-debug clearance",
        ).clearance(0.30)
        self.board_edge_clearance_rule = design_constraint(
            IsCopper, IsBoardEdge, name="0.50 mm board edge clearance"
        ).clearance(0.50)

        # Continuous bottom ground plane plus a top ground fill. The explicit
        # through vias above connect both layers and shorten return paths.
        self.ground_pours = [
            Pour(
                rectangle(37.0, 27.0, radius=1.5),
                layer=0,
                isolate=0.20,
                rank=1,
                orphans=False,
            ),
            Pour(
                rectangle(37.0, 27.0, radius=1.5),
                layer=-1,
                isolate=0.20,
                rank=1,
                orphans=False,
            ),
        ]
        self.gnd += self.ground_pours[0]
        self.gnd += self.ground_pours[1]

        # Code-defined top-layer route tree. Shared supply trunks terminate at
        # RoutePoints, so branches meet once at a deliberate junction instead
        # of overlapping as independent point-to-point requests.
        self.routes = [
            # USB-C source configuration and 5 V input path.
            Route(self.usb_c.CC1, self.cc1_rd.p1, layer=0),
            Route(self.usb_c.CC2, self.cc2_rd.p1, layer=0),
            Route(self.usb_c.VBUS0, self.usb_c.VBUS1, layer=0),
            Route(self.usb_c.VBUS1, self.usb_c.VBUS2, layer=0),
            Route(self.usb_c.VBUS2, self.usb_c.VBUS3, layer=0),
            Route(
                self.usb_c.VBUS2,
                self.vbus_nodes["entry"].port,
                layer=0,
                sketch=[(-10.5, 3.5)],
            ),
            Route(self.vbus_nodes["entry"].port, self.ldo.Vin, layer=0),
            Route(self.vbus_nodes["entry"].port, self.ldo_input.p1, layer=0),

            # 3.3 V source and explicit perimeter distribution tree.
            Route(self.ldo.Vout, self.ldo_output.p1, layer=0),
            Route(self.ldo.Vout, self.vdd_nodes["source"].port, layer=0),
            Route(
                self.vdd_nodes["source"].port,
                self.vdd_nodes["left"].port,
                layer=0,
                sketch=[(-3.0, 4.5), (-2.5, -2.75)],
            ),
            Route(self.vdd_nodes["left"].port, self.mcu.VDD_3, layer=0),
            Route(
                self.vdd_nodes["left"].port,
                self.vdd_nodes["top"].port,
                layer=0,
                sketch=[(-2.5, 2.0)],
            ),
            Route(
                self.vdd_nodes["top"].port,
                self.vdd_decoupling[1].p1,
                layer=0,
                sketch=[(0.75, 6.8)],
            ),
            Route(self.vdd_decoupling[1].p1, self.mcu.VDD_2, layer=0),
            Route(
                self.vdd_nodes["left"].port,
                self.vdd_nodes["bottom"].port,
                layer=0,
                sketch=[(-2.5, -5.5)],
            ),
            Route(
                self.vdd_nodes["bottom"].port,
                self.mcu.VBAT,
                layer=0,
                sketch=[(1.25, -8.0)],
            ),
            Route(
                self.vdd_nodes["bottom"].port,
                self.vdd_nodes["right_bottom"].port,
                layer=0,
                sketch=[(4.0, -8.0)],
            ),
            Route(
                self.vdd_nodes["right_bottom"].port,
                self.vdda_1u.p1,
                layer=0,
                sketch=[(7.0, -8.0), (7.0, -6.8)],
            ),
            Route(self.vdda_1u.p1, self.vdda_100n.p1, layer=0),
            Route(self.vdda_100n.p1, self.mcu.VDDA, layer=0),
            Route(
                self.vdd_nodes["right_bottom"].port,
                self.vdd_nodes["right"].port,
                layer=0,
                sketch=[(10.5, -2.0)],
            ),
            Route(self.vdd_nodes["right"].port, self.mcu.VDD_1, layer=0),
            Route(self.mcu.VDD_1, self.vdd_decoupling[0].p1, layer=0),
            Route(self.mcu.VDD_3, self.vdd_decoupling[2].p1, layer=0),
            Route(
                self.vdd_nodes["right"].port,
                self.vdd_nodes["swd"].port,
                layer=0,
                sketch=[(10.5, 5.5)],
            ),
            Route(self.vdd_nodes["swd"].port, self.swd.p[5], layer=0),

            # Boot strap and SWD signals.
            Route(self.mcu.BOOT0, self.boot0_pd.p1, layer=0),
            Route(self.mcu.PA13, self.swd.p[2], layer=0),
            Route(self.mcu.PA14, self.swd.p[1], layer=0),
            Route(
                self.mcu.NRST,
                self.swd.p[4],
                layer=0,
                sketch=[(11.2, -4.25), (11.2, 8.5), (6.54, 8.5)],
            ),
        ]


class ValidationBoard(Board):
    shape = rectangle(38, 28, radius=2)
    signal_area = rectangle(38, 28, radius=2)


class STM32F103MinimumSystem(Design):
    """Educational two-layer design; not released for fabrication."""

    board = ValidationBoard()
    substrate = SampleSubstrate()
    circuit = MinimumSystemCircuit()
