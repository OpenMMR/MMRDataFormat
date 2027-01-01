---
layout: home

hero:
  name: MMRDataFormat
  text: Open data for wireless magnetic sensors
  tagline: Measurements with magneto-mechanical resonators, LC circuits and magnetoelastic strips, in self-describing HDF5 files that hold everything needed to interpret them. Draft, format version 0.3.
  image:
    src: /hero.svg
    alt: Sketches of a torsional and a cantilever MMR, an LC circuit and a magnetoelastic strip, each radiating
  actions:
    - theme: brand
      text: Read the specification
      link: /spec/01-overview
    - theme: alt
      text: Schemas
      link: /schema/
    - theme: alt
      text: GitHub
      link: https://github.com/OpenMMR/MMRDataFormat

features:
  - title: Complete
    details: Besides the received samples, a file holds the geometry of coils and magnetometers, the transfer functions of the transmit and receive chains, what was sent, when each frame was taken, and what is known about the sensors.
  - title: Self-describing
    details: Every file carries the text of the schema it was written with, so it can be checked and documented without the program that wrote it.
  - title: Planned, commanded, measured
    details: The plan, what each transmit channel was told to send, and what was received are kept apart, so adaptive measurements stay reproducible.
  - title: Readers in Python and Julia
    details: Both read a file into nested dictionaries and arrays, check it against its schema and fill in defaults. They need only an HDF5 library.
---
