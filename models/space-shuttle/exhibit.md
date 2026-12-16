---
title: Space Shuttle
category: spacecraft
status: published
year: "1981–2011"
sortYear: 1981
place: NASA, Kennedy Space Center, Florida
summary: Open the payload bay, look into the two-deck crew cabin, and follow thirty years of flights from the first glide tests to the last landing.
card: card.jpg
hero: hero.jpg
model: model.glb
timeline: true
scale: "1:1 (1 unit = 1 m)"
environment: studio
view:
  position: [30, 10, 28]
  target: [0, 5, 0]
hide: [Prop_]
insideHide: [Env_]
section:
  axis: x
  start: 0.82
  camera:
    position: [9, 7, 7]
    target: [-2, 5, 0]
specs:
  - { label: Orbiter length, value: "122 ft (37.2 m)" }
  - { label: Wingspan, value: "78 ft (23.8 m)" }
  - { label: Height on runway, value: "57 ft (17.3 m)" }
  - { label: Payload bay, value: "60 × 15 ft" }
  - { label: Launch stack height, value: "184 ft" }
  - { label: Weight at liftoff, value: "about 4.5 million lb" }
  - { label: Missions, value: "135 (1981–2011)" }
  - { label: Crew, value: "Usually 5 to 7, up to 8" }
parts:
  - name: Crew cabin
    note: A pressurized module with two decks. Pilots flew from the flight deck, and the crew ate, slept and worked on the middeck below.
    match: [Cabin_, Window_]
  - name: Payload bay and doors
    note: A 60 ft long cargo hold. The doors opened in orbit, and radiators on their inner faces got rid of heat.
    match: [PayloadBay_, Doors_]
  - name: Robot arm
    note: The 50 ft Canadarm, built in Canada, could lift satellites out of the bay and catch them again.
    match: [Arm_]
  - name: Main engines
    note: Three reusable engines burned liquid hydrogen and oxygen from the external tank for the 8½ minute climb to orbit.
    match: [SSME_]
  - name: Orbital maneuvering and thruster pods
    note: Two OMS engines in the tail pods changed orbit and slowed the orbiter for reentry. Small thrusters in the nose and pods steered it.
    match: [OMS_, RCS_]
  - name: Power
    note: Fuel cells under the bay floor combined hydrogen and oxygen to make electricity, and drinking water as a by-product.
    match: [Power_]
  - name: Landing gear
    note: Three gear legs dropped out of the belly seconds before touchdown.
    match: [Gear_]
  - name: Airframe and heat shield
    note: An aluminum airframe covered with silica tiles and blankets. The nose cap and wing edges used reinforced carbon-carbon for the hottest spots.
    match: [Fuselage_, Wing_, Tail_, BodyFlap]
hotspots:
  - label: Cockpit windows
    object: Window_Cockpit
    text: Six forward windows, two overhead windows and two aft windows. The aft ones let the crew watch the payload bay while working the robot arm.
  - label: Payload bay doors
    object: Doors_Starboard
    text: The doors had to open within hours of reaching orbit, because their radiators were the orbiter's main way to shed heat.
  - label: Main engines
    object: SSME_1_Center
    text: Each main engine made about 394,000 lb of thrust at sea level. The engines were inspected and reused after each flight.
  - label: OMS pod
    object: OMS_Pod_Left
    text: Each pod held one orbital maneuvering engine and a cluster of steering thrusters, with their own propellant tanks.
  - label: Wing leading edge
    object: Wing_Left
    text: The wing edges reached nearly 3,000 °F during reentry and were protected by gray reinforced carbon-carbon panels.
  - label: Nose thrusters
    object: RCS_Forward
    text: Small thrusters around the nose turned the orbiter in space, where its wings and tail could do nothing.
  - label: Main landing gear
    object: Gear_Main_Right
    text: The orbiter landed as a glider at about 215 mph. It had no engine power for a second try.
  - label: Body flap
    object: BodyFlap
    text: The flap under the engines trimmed the nose angle during reentry and shielded the engines from heat.
facts:
  - The orbiter landed with no engine power. Every landing was a glide, on a descent about seven times steeper than an airliner's.
  - About 24,000 heat shield tiles covered the orbiter, and nearly every one had a different shape and its own part number.
  - The two solid rocket boosters made about three-quarters of the thrust at liftoff. They parachuted into the ocean and were reused.
  - The external tank was the only big part that was not reused. The first two flew painted white, and later tanks were left bare orange to save weight.
  - Five orbiters flew in space, Columbia, Challenger, Discovery, Atlantis and Endeavour. Discovery flew the most, 39 missions.
  - Fourteen astronauts died in the Challenger accident in 1986 and the Columbia accident in 2003.
sources:
  - title: "NASA: STS-1 mission page"
    url: https://www.nasa.gov/mission/sts-1/
  - title: "NASA Kennedy Space Center: Space Shuttle era facts (PDF)"
    url: https://www3.nasa.gov/centers/kennedy/pdf/566306main_shuttle-era-facts.pdf
  - title: "NASA: Space Shuttle program overview"
    url: https://www.nasa.gov/space-shuttle/
  - title: "Historic American Engineering Record TX-116-A: measured drawings of orbiter Discovery (Wikimedia Commons)"
    url: https://commons.wikimedia.org/wiki/File:Starboard_Elevation_-_Space_Transportation_System,_Orbiter_Discovery_(OV-103),_Lyndon_B._Johnson_Space_Center,_2101_NASA_Parkway,_Houston,_Harris_County,_TX_HAER_TX-116-A_(sheet_4_of_14).tif
  - title: "National Park Service: HAER documentation of NASA's Space Shuttle program"
    url: https://www.nps.gov/articles/000/haer-nasa-documentation.htm
  - title: "ESA: Space Shuttle technical facts"
    url: https://www.esa.int/Science_Exploration/Human_and_Robotic_Exploration/Space_Shuttle/Shuttle_technical_facts
  - title: "Wikipedia: Space Shuttle orbiter"
    url: https://en.wikipedia.org/wiki/Space_Shuttle_orbiter
---

## History

NASA began designing a reusable spacecraft in 1969, as the Apollo Moon landings were winding down. The idea was a winged orbiter that would launch like a rocket, carry crews and large cargo to orbit, and land on a runway so it could fly again.

The test orbiter Enterprise flew glide tests off the back of a Boeing 747 in 1977. On April 12, 1981, Columbia launched on STS-1, the first Space Shuttle mission, with John Young and Robert Crippen aboard. Over the next thirty years five orbiters flew 135 missions. They launched and repaired the Hubble Space Telescope, sent probes to Venus and Jupiter, and carried most of the International Space Station into orbit piece by piece.

Two orbiters and their crews were lost: Challenger during launch in 1986 and Columbia during reentry in 2003. Atlantis landed for the last time on July 21, 2011, ending the program.

## How it works

At launch the orbiter rode on the side of the orange **external tank**, with a **solid rocket booster** on each side. The boosters burned for about two minutes and dropped away. The orbiter's three **main engines** kept burning propellant from the tank until it was nearly in orbit, and then the tank fell away and broke up over the ocean.

In orbit the crew opened the **payload bay doors** and used the **robot arm** to move cargo. To come home, the **OMS engines** slowed the orbiter by a few hundred feet per second, and it fell back into the atmosphere belly first. The **heat shield** took temperatures up to about 3,000 °F, and the orbiter then glided to a runway landing.

Switch to **Inside** above to see the two-deck **crew cabin** and the payload bay. The section slider cuts across the orbiter so you can look through the cabin, the bay or the engines.

## Building it

The shape was measured from the Historic American Engineering Record's measured drawings of the orbiter, which give the side, top, front and rear outlines at full scale. The **Timeline** mode follows eight steps of the program, from the 1977 glide tests to the last landing in 2011. Each step also shows a NASA photo of the real event, so you can compare it with the model. Click a picture to see it larger.
