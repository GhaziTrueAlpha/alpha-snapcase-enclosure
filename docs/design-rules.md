# Snap-fit and enclosure design rules

## Clearance and cavity
- Board clearance applies to both horizontal axes. Wire allowance extends only the length axis.
- Interior height is board height + clearance + lid flange depth + 1 mm of vertical headroom. The lid flange never reaches down into the component envelope.
- The lid flange outer size is the cavity size minus twice lip clearance. Its ring wall is flange_wall thick.

## Cantilever latch check
- Bending strain at the latch root is epsilon = 1.5 * t * y / L^2, where t is latch thickness, y is hook engagement depth and L is effective beam length.
- Allowable strain targets: PLA 0.015, PETG 0.018, ABS or ASA 0.025 to 0.030. Repeated opening and closing calls for a lower value.
- Snap windows are cut through the latch side walls. Window bottom is lidBottom minus beamLength and must stay at least 4 mm above the full base floor zone.

## Material starting points
- PETG: tough, layer-friendly snap tabs; dry filament before printing.
- PLA: stiff and accurate, but use a lower allowable strain or anneal-free design to avoid creep.
- ABS/ASA: good chemical resistance and higher strain tolerance; print in an enclosure.
- Orient the base and lid with the long axis on X and keep wall lines continuous around the latch tab root.
