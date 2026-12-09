# What the trackball project taught us

Three weeks, more than twenty printed versions, from a modified Big BTU shell through the round Spicchio body to Pinza Vite and its lighter form Trifoglio. Each lesson below cost at least one print unless it says otherwise.

## Fixed facts about the Ploopy Nano 2

| Fact | Value | How we know |
|---|---|---|
| Ball | 38.1 mm, centre 33.5 mm above the desk | measured from the working shell |
| Switch position | 21.4 mm from the ball's vertical axis, 2.3 mm outside the ball's equator | measured from the files |
| Switch | Panasonic EVQ-Q2D02W: 0.5 N, 0.2 mm travel | part number from Ploopy's schematic; force and travel from distributor summaries, datasheet not read |
| Switch tip height above the top's underside | 1.7 mm by our earlier measure, 1.45 to 1.5 mm by the Ploopy pad | unresolved. The adjuster screw makes it not matter |
| Sensor lens | 7.4 x 9.0 mm | owner's calipers |
| Bearings | three, 120 degrees apart, aimed at the ball centre from 30 degrees below the equator | from the community shell |
| Board tray | copied from the community Big BTU bottom | the one fit never changed |

## The button

1. **Press over the switch, or the key tips.** In Spicchio the thumb landed 31 mm from the ball axis with the switch at 21.4 mm. After the click the key turned about the switch tip, the lower hinge strips went into compression and creased. Three versions were lost to this.
2. **Push in the direction the mechanism moves.** A thumb on a side wall pushes inward. Pinza turns that into a downward press with a pivot low and outboard, 29.7 mm from the ball axis, 8.3 mm from the switch.
3. **A strip in compression buckles.** Ramping the ends moved the crease to the middle. Thick middles with thin ends helped. Twisting webs that are never in compression ended the problem.
4. **More parallel strips do not help.** They raise click force and tipping stiffness together.
5. **The switch has 0.2 mm of travel, the same size as print error.** No printed stop can sit between the click and the switch's own bottom. The switch stops a normal click; the printed stop, a 1.1 mm slot behind the key, only catches a hard squeeze.
6. **Let a screw set the rest position.** A printed pad height cannot be trusted to 0.1 mm. An M3 screw through the key, turned in until the switch clicks and backed off a quarter turn, removes print error, bridge sag and the unknown switch height in one move. The owner called the result "works great".
7. **A key that is one piece with the body through its hinge feels solid.** A separate key resting on pegs rattled and rolled.
8. **Low and steep pushes do not click.** With the pivot at the foot of the face, a push in the bottom third that also points downward passes through the pivot line. The usable zone is the upper two thirds.
9. **Feel the owner liked:** about 0.8 to 1.1 N at the thumb, 0.3 to 0.6 mm of travel, a firm stop, no play at rest, moving mass under about 4 g.

## The body

1. **A control must grow out of the main form.** A separate thumb lobe was rejected as tacked on. Pinza's key is the flat of one face.
2. **Copy only what you need from a donor file.** The first Vite bottom inserted the whole Big BTU bottom and carried its lowered button deck, outline wall, raised rim and a stray hole. The owner saw it at once. Take the board pocket and fill the rest flush.
3. **A copied dimension is not a checked dimension.** The lens hole came from the donor at 0.1 and 0.2 mm clearance and was too small.
4. **A lighter body slides sooner.** Trifoglio is 20 % lighter than Vite and needs a friction coefficient of about 0.77 against a mid-key thumb push. Bare PETG gives roughly 0.2 to 0.4, so it needs rubber feet. Six feet, not four: with four, a hand on the front edge tipped it at about 2 N.
5. **Check a derived shape against the proven one by subtraction.** Sospeso's smaller base cut 11.2 mm3 into the board pocket; the designer's own check, limited to a region, read zero. Compare the whole pocket and the whole key against the printed files.

## Method

1. **Measure from the files, never assume.** The switch position was wrong more than once before it was measured.
2. **Test piece first.** A 20 x 38 mm cut of the real top proved slots, webs and the screw thread before a full top was printed. Cut it from the real part; a hand-built stand-in once fused a slab to the key.
3. **Scan overhangs numerically** and list every hanging surface with its span and direction. A 1 mm ledge inside the palm rest collar only showed up in the scan.
4. **Limit any hugging wall to 45 degrees** when it follows another part's profile upward.
5. **Three concepts, rendered, then choose.** A design subagent briefed as an Italian industrial designer produced three versions a round; the owner picked from images each time. Its numbers still need an independent check before printing.

## Open

- Trifoglio: which of bearing fit, lens fit, clamp screws and sliding the owner has confirmed.
- Palm rest: not printed. Dome height of 28 mm is a choice, not a measurement. The body can slide forward out of the collar.
- Hinge stress in a hard pinch high on the key is calculated near yield with assumed PETG strength.
- Every force and stiffness figure rests on assumed material numbers.
