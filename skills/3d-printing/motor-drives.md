# Driving printed parts from motors

Read this before designing the joint between a motor shaft and a printed part (pinion, gear, pulley, capstan or
tendon drum, coupler), and when reviewing a design before its final print.

## The rule

Carry the motor's torque into the print through **metal on the shaft**: a bought metal hub, pulley or pinion, with
the printed part bolted to it. Where the printed part must sit on the shaft itself, give the shaft a **D-flat** and
the part a matching D-bore, so the shape carries the torque. A grub screw holding a printed part by friction on a
round shaft slips sooner or later; it is fine for a quick test print, never for the final one.

## Why grub screws in plastic slip

- A set screw holds by friction, roughly in proportion to its seating torque. An M3 (#4) set screw is rated for
  about 0.56 N·m of seating torque in steel threads, more than printed threads take
  ([ASME B18.3 table](https://cdn2.shopify.com/s/files/1/0056/7856/3437/files/SocketsSetscr.pdf)).
- The plastic under the screw relaxes: printed PLA held at constant strain lost 11–14 % of its stress in 500 s at
  room temperature, more after heat ([Materials 15(10) 3509](https://www.mdpi.com/1996-1944/15/10/3509)).
- Reversing loads back a set screw out ([Machine Design](https://www.machinedesign.com/fasteners/setscrews)); a
  stepper reverses on every move. Clamp collars hold up to twice what set-screw collars hold
  ([Ruland](https://www.ruland.com/technical-resources/technical-articles/technical-article-what-are-shaft-collars)).
- Seen in builds: a printed pulley with captive nuts still loosened every few days
  ([shane.engineer](https://www.shane.engineer/blog/actually-good-3d-printed-pulleys)); a second screw did not stop
  a round-shaft pulley slipping, filing flats did ([michaelteeuw.nl](https://michaelteeuw.nl/post/pulley-belt-transmission));
  Dexter's arm drooped as motor shafts slipped in printed couplers, and its motors got D-shafts
  ([Dexter issue #2](https://github.com/HaddingtonDynamics/Dexter/issues/2)).
- No measured holding torque of a set screw in plastic was found (2026-12).

## What printed arms do

BCN3D Moveo, PAROL6, Thor and Voron put bought metal pulleys or couplers on the motor shafts and print only the
large driven parts; PAROL6 and Voron add threadlocker on the set screws, Voron with one screw on the shaft's flat.
A CMU capstan winch bolts its printed drum to a Pololu aluminium hub; the ODRI actuator bonds an aluminium pulley to
the shaft with Loctite 648.

## Options, best first

1. **Metal hub with the printed part bolted on**, or a bought pulley or pinion. Check the stock first: module 1 and
   1.5 pinions are common, module 1.25 is rare.
2. **Metal hub with printed teeth bonded or pressed on.** Very reliable; needs a lathe or a donor part.
3. **Printed D-bore on a D-flat**, a long hub, a steel grub screw on the flat threaded into a steel nut or brass
   insert, threadlocker. The shape carries the torque; the screw only stops the part walking along the shaft.
4. **Adhesive on a D-shaft.** Permanent; how well it bonds to PLA or PETG is untested.
5. **Cross-pin through a drilled shaft.** Strong, but drilling a hardened motor shaft risks the motor.
6. **Printed split clamp hub** with a bolt and nut: the printed clamp still creeps.

Option 3 is acceptable only when the reversing torque is low, the screw can be reached for re-tightening, and a
slip would be noticed (closed loop or homing). A stepper pinion or capstan drum under full motor torque, which also
takes the rope's radial pull, belongs in option 1.

## Final check

Before the final print, go through every motor shaft in the design and name how each printed part on it is driven.
Each one is option 1, 2 or 3 above, with option 3 justified by its low torque.
