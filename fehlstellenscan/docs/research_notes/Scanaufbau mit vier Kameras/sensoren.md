# Low-cost sensors (besides cameras) for a DIY four-side beam scanner (as of 01.12.2026)

Scope: sensors that add measurable value to the HNEE Altholz beam scanner (beams 80-120 x 200-240 mm, 1.6-3.6 m, pushed by hand over roller stands through a 60 cm box, four Pi-class cameras). Budget for sensors about 50-150 EUR.
Price notes: all prices were collected on 01.12.2026 from search snippets or shop pages. Only the Berrybase VL53L1X price was read directly from the shop page. All others are marked "(snippet)" and should be checked before ordering. Items marked "UNVERIFIED" have no source.

## 1. Position along the beam (measuring wheel / encoder, optical flow, draw-wire)

### Takeaway
A spring-loaded measuring wheel with an incremental quadrature encoder, counted by a Raspberry Pi Pico (RP2040 PIO), is the cheapest reliable way to get position. Its resolution is far finer than needed (under 0.1 mm per count), and its accuracy is set by wheel slip and the wheel's diameter calibration, not by the encoder. An optical-flow sensor (PAA5100JE, about 21-25 EUR) works without contact but has a speed limit of about 1.1 m/s and an unproven scale accuracy on rough, dirty old wood. It is a backup or cross-check, not the main sensor.

### Cited Findings
- Raspberry Pi's official `quadrature_encoder` PIO example (pico-examples, BSD-3) counts a 2-pin encoder in a PIO state machine. It keeps a 32-bit wrapping counter that the host reads with `quadrature_encoder_get_count`. Each encoder uses one PIO state machine, and a "substep" variant exists for low speeds. — [fabacademy copy of quadrature_encoder.pio](https://fabacademy.org/2026/labs/ulb/students/Michel-Osee/code/RP2040/pio_quadrature_encoder/quadrature_encoder.pio); [element14: Pico PIO rotary decoder](https://community.element14.com/products/raspberry-pi/b/blog/posts/pico-pio-state-machine-implements-a-peripheral-rotary-decoder---1-example); [quadrature_encoder_substep example](https://sourcevu.sysprogs.com/rp2040/examples/pio/quadrature_encoder_substep/files/quadrature_encoder_substep.c)
- PAA5100JE "near" optical flow sensor (Pimoroni breakout): working distance 15-35 mm, 42° field of view, 242 fps, maximum speed 1.14 m/s at 25 mm from the surface, SPI, Python library for the Pi. — [The Pi Hut](https://thepihut.com/products/paa5100je-near-optical-flow-spi-breakout); [Pimoroni](https://shop.pimoroni.com/products/paa5100je-optical-tracking-spi-breakout)
- PAA5100JE prices: Kiwi Electronics 20.99 EUR excl. VAT (snippet); Kubii 24.95 EUR incl. VAT (snippet); The Pi Hut £20.70 excl. VAT (snippet). Also sold by buyzero.de (DE). — [Kiwi Electronics](https://www.kiwi-electronics.com/en/electronics-parts-components-113/sensors-116/liquid-flow-sensors-386/paa5100je-near-optical-flow-spi-breakout-10902); [Kubii](https://kubii.com/en/modules-sensors/3355-paa5100je-near-optical-flow-spi-breakout-module-769894018262.html); [buyzero.de](https://buyzero.de/products/paa5100je-optical-tracking-spi-breakout)
- Industrial practice for comparison: a German sawmill (I.B.H.) logs metal hits on logs "with the exact position" along the conveyor, so position tracking with a conveyor encoder is standard there. — [Mesutronic case study](https://www.mesutronic.de/en/cutting-without-a-break-increasing-process-reliability-in-sawmills-with-metal-detectors/)

### Inferences
- Resolution (own calculation): a 600 PPR encoder read in x4 quadrature gives 2400 counts per revolution. On a 65 mm wheel (circumference 204.2 mm) that is about 0.085 mm per count. On a 200 mm circumference wheel with a 360 PPR encoder it is about 0.14 mm per count. Either is far finer than the camera footprint, so a cheap 100-600 PPR encoder is enough.
- Accuracy (own estimate, not measured): a 1 % error in the assumed wheel diameter gives 36 mm error over 3.6 m. Calibrate once by pushing a beam of known length (tape-measured) through and setting mm per count from that. Slip on a rough, warped Altholz surface is the main risk. Countermeasures: a rubber-tread wheel (e.g. 200 mm circumference "Messrad" with a rubber ring), spring or gas-strut preload onto a flat face (best the underside, which rests on the rollers and stays at a fixed height), and a second check from the image overlap.
- An even simpler option: put the encoder on one of the roller-stand rollers. That only works if the beam does not slip on the roller. With hand pushing, short lifts of the beam are likely, so a separate pressed-on wheel is safer.
- AS5600 magnetic angle sensor (12-bit absolute, I2C): it can work as an encoder if read quickly, but it needs software unwrapping and fast polling. A quadrature encoder counted in the Pico's PIO is more robust against missed turns. (General design knowledge; no source fetched.)
- Draw-wire (cable) encoders give absolute position without slip but must be hooked onto each beam. For 3.6 m strokes they are bulky and industrial units are expensive. Not attractive for a hand-pushed process. UNVERIFIED prices.
- The optical-flow sensor needs a constant 15-35 mm gap. A warped beam (bow, wane) changes the gap and with it the scale. Use it as a slip check next to the wheel, if at all.
- Timestamps: if the Pico counts and sends position over USB serial with a timestamp, the Pis can tag each frame with its position. Alternatively, the Pico triggers the cameras every N mm, which fits "25 % overlap" exactly.

### Gaps
- No German shop prices were collected for incremental encoders (e.g. 360/600 PPR optical encoders on Amazon.de/AliExpress, typically sold in the 10-30 EUR class, UNVERIFIED) or for measuring wheels with rubber tread (UNVERIFIED).
- No published test of measuring-wheel slip on rough old timber was found.
- No source on PAA5100JE scale accuracy (mm per count) on wood surfaces was found.

## 2. Distance sensors for automatic px/mm per face

### Takeaway
To reach a scale error of 0.3 %, distance must be known to about ±1-1.5 mm (own calculation, see below). Single-point ToF modules (VL53L1X, VL53L4CX, TF-Luna, Waveshare TOF) are specified at ±2-6 cm or a few percent and are not good enough. Ultrasonic sensors are worse. Only phase-type "laser rangefinder" modules (e.g. JRT U8x series, specified at ±1 mm, about 3 Hz) are in range, and their specs come only from marketplace listings. The most accurate and cheapest option is to measure the face height with the camera itself: put a line laser in the image (see 4) or exploit the fixed geometry (bottom face on the rollers, one side against a fence).

### Cited Findings
- ST VL53L1X: range about 30 mm to 4 m (distributor sheet). An ST presentation gives accuracy of about 1.5 % (white target) and 2.5 % (grey target) with an offset of ±25 mm. This is a secondary source; the datasheet's accuracy table (DS12385, section 3.2) could not be extracted here. — [ST product page](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html); [ST Technology Tour slides (J. Kvam)](https://www.st.com/content/dam/AME/2019/technology-tour-2019/anaheim/presentations/T2S8_Anaheim_Speed_of_Light_J.Kvam.pdf)
- Pololu VL53L1X carrier at Berrybase: 22.95 EUR incl. VAT, in stock (read 01.12.2026). Range 4-400 cm, 1 mm resolution (readout step, not accuracy), I2C, 2.6-5.5 V. — [Berrybase](https://www.berrybase.de/pololu-vl53l1x-time-of-flight-distanzsensor-mit-spannungsregler-max.-400cm)
- Other VL53L1X offers: Pimoroni breakout at buyzero.de 22.99 EUR (snippet); Chinese modules on eBay about 4-5 EUR (snippet). — [buyzero.de](https://buyzero.de/products/vl53l1x-time-of-flight-tof-sensor-breakout); [eBay.de](https://www.ebay.de/itm/335880426834)
- VL53L4CX: no mm accuracy figure was found in accessible sources. An ST community answer says "+/- 3 %" is the best that can be guaranteed and that it breaks down at very close distances (forum, not a spec). The sister part VL53L4CD lists ±7 mm at 1-100 mm. No repeatability spec exists in these datasheets. — [ST community thread](https://community.st.com/imaging-sensors-49/vl53l4cx-calibration-value-instability-167430); [VL53L4CD datasheet (Pololu)](https://pololu.com/file/0J2060/vl53l4cd.pdf); [ST community: VL53L4CD repeatability](https://community.st.com/imaging-sensors-49/vl53l4cd-repeatability-of-small-measurements-13100)
- Benewake TF-Luna: accuracy ±6 cm at 0.2-3 m, ±2 % at 3-8 m (90 % white target, 25 °C), minimum distance 0.2 m. Price: Waveshare 27.21 EUR (snippet), DFRobot US$24.90. — [DFRobot SEN0340](https://www.dfrobot.com/product-1995.html); [Waveshare datasheet](https://files.waveshare.com/upload/c/c3/SJ-GU-TF-Luna_A05_Datasheet.pdf)
- TFmini Plus: ±5 cm at 0.1-5 m. Waveshare TOF Laser Range Sensor (D), 40 m: ±3 cm, UART 3.3 V TTL, I2C. — [Waveshare TFmini Plus wiki](https://waveshare.com/wiki/TFmini_Plus_LiDAR_Range_Sensor); [openelab: Waveshare TOF (D)](https://openelab.io/products/waveshare-tof-laser-range-sensor-d-40m-uart-i2c-io-module)
- JRT laser distance modules (U81/U85 series): marketplace listings give ±1 mm accuracy, 0.03-20 m, 3 Hz, TTL UART, supply 2.0-3.3 V or 2.5-3.3 V (listings disagree). An Arduino library (`u8xlaserdistance`) supports the U8x series over UART. No official JRT datasheet was read. — [Arduino library reference](https://reference.arduino.cc/reference/en/libraries/u8xlaserdistance); [JRT product page](https://www.jrt-measure.com/micro-laser-distance-sensor/56946561.html); [made-in-china listing U85](https://m.made-in-china.com/product/Uart-Laser-Distance-Module-Ttl-Port-898157585.html)
- Laser triangulation displacement sensors on wood: Sandak and Tanaka (2003) found that measuring dark and high-density wood surfaces was "imperfect", and accuracy depended on density, colour, sensor position and profile shape. This matters for any optical sensor on weathered, dark Altholz. — summary in search result for [J Wood Sci (Sandak & Tanaka 2003)](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-002-0486-6.pdf)

### Inferences
- Required accuracy (own calculation): scale error ≈ distance error / working distance. The reported case (15 mm → 3.3 %) implies a working distance of about 450 mm. For 0.3 % at 300-450 mm you need ±1-1.4 mm, for 1 % about ±3-4.5 mm.
- So: TF-Luna (±60 mm) and the 40 m ToF modules (±30 mm) are unusable for scale. VL53L1X (±25 mm offset, a few % on grey wood) only helps after per-unit offset calibration, and even then it averages over a wide cone (several cm spot at 30-40 cm) that also catches the rollers and the box frame. It is fine as a presence switch ("beam in box") but not for px/mm. Ultrasonic HC-SR04 has an even wider cone and is affected by temperature; not useful (general knowledge, no source fetched).
- JRT-type ±1 mm modules would be accurate enough on paper but run at about 3 Hz, need a visible red class 2 spot, and the spec is unconfirmed on dark rough wood. Price class on AliExpress/Amazon roughly 20-50 EUR per module (UNVERIFIED). Four of them (one per face) would use most of the sensor budget.
- Better idea, geometry first: the bottom face lies on the rollers, so its distance to the bottom camera is fixed and can be calibrated once. If one side face runs along a fixed fence/guide rail, that side is fixed too. Only the top face and the second side face depend on the beam dimensions. Those can be measured once per beam with a caliper or folding rule (1 mm) and entered, or, better, measured from the images with a laser line (section 4) or a printed scale strip on the rollers/fence in the image.
- A calibration target that the camera can see (e.g. ArUco/ChArUco marker or ruler on the fence at the face plane) gives px/mm directly from the image, without any extra sensor.

### Gaps
- Exact VL53L1X datasheet figures (ranging error and repeatability per mode) were not extracted; the PDF could not be converted here. Check DS12385 section 3.2.
- No verified EU shop price or datasheet for JRT ±1 mm modules.
- No source compared these sensors on dark, rough reclaimed wood.

## 3. LiDAR and depth cameras

### Takeaway
None of the affordable depth cameras resolves sub-mm cracks. The best close-range one, the RealSense D405, is specified at ±2 % at 50 cm (about ±10 mm) and is marketed with "0.1 mm" defect detection only at very short range (7 cm). The Arducam ToF camera for the Pi (240x180) is at ±2-4 cm. Depth cameras can capture coarse shape (cross-section, bow, large wane), but a laser line with the existing cameras (section 4) does that more precisely and cheaper.

### Cited Findings
- RealSense D405: ideal range 7-50 cm, depth accuracy ±2 % at 50 cm, minimum depth 7 cm at 480p. The vendor advertises "defect detection accuracy as good as 0.1 mm", which refers to very close range. Launch price US$259; current prices vary widely, and one RS listing showed stock from 30 April 2026. — [RealSense D405 page](https://intelrealsense.com/depth-camera-d405/); [The Robot Report (launch)](https://www.therobotreport.com/intel-adds-short-range-realsense-d405-depth-camera/); [RS Online](https://uk.rs-online.com/web/p/depth-cameras/2650902)
- RealSense was spun out of Intel in July 2025 as an independent company (US$50 M Series A from Intel Capital and MediaTek), keeps the product line and support, and launched the D555 PoE camera. — [Tom's Hardware](https://www.tomshardware.com/tech-industry/realsense-completes-spin-out-from-intel-gets-usd50-million-in-funding-from-intel-capital-and-mediatek); [Vision Systems Design](https://vision-systems.com/embedded/article/55303384/intel-completes-realsense-spinoff)
- Arducam ToF camera for Raspberry Pi: 240x180 pixels, 30 fps depth on Pi 4/CM4, range 2 m (near) / 4 m (far). Accuracy: far ±2 cm, near ±4 cm (launch FAQ); product page says "1 % accuracy". Price: The Pi Hut £48.90 incl. VAT (snippet). — [Arducam product page](https://www.arducam.com/product/time-of-flight-camera-for-raspberry-pi/); [CNX Software](https://www.cnx-software.com/2022/09/01/arducam-tof-camera-adds-depth-sensing-to-raspberry-pi/?amp=1); [The Pi Hut](https://thepihut.com/products/time-of-flight-camera-for-raspberry-pi)

### Inferences
- Required depth resolution per defect (own estimate):
  - Surface cracks and checks: width often under 1 mm, depth several mm. A depth camera would need sub-0.5 mm noise with sub-mm lateral pixels. Out of reach for all products above. Cracks remain a 2D image task (YOLO on RGB, possibly with raking light).
  - Spalling / Ausbrüche, insect holes, larger damage: 1-5 mm deep. Needs about 0.5-1 mm depth noise → laser line triangulation, not ToF.
  - Wane (Baumkante), missing edges, cross-section shape: 5-30 mm features. A laser line easily resolves this; D405 at close range could too.
  - Bow, twist, cupping over 1.6-3.6 m: millimetres over metres. Needs a long baseline (encoder + profile over the length), not a single depth image.
- At about 30 cm working distance, D405 (±2 %) gives roughly ±6 mm. Not useful for px/mm or spalling. With a 60 cm box and four faces, four depth cameras (each well above 200 EUR) would break the 700 EUR budget.
- iPhone LiDAR, Kinect, Orbbec, OAK-D Lite: not researched in detail. iPhone LiDAR and Kinect-class sensors are designed for room-scale depth with cm-level resolution (general knowledge, UNVERIFIED); no evidence they help with sub-mm wood defects.

### Gaps
- No current (2026) EU shop prices for D405/D435, Orbbec Femto/Astra or OAK-D Lite were found.
- No study of depth cameras on wood surface defects was found.

## 4. Laser line triangulation with the existing cameras

### Takeaway
A class 2 (or class 1) line laser per face plus the face's own Pi camera is the sensor with the most value per euro. It gives the exact face distance (→ automatic px/mm per image), a height profile across each face, and, together with encoder position, a 3D height map of wane, spalling and warp. Expected depth resolution at 0.1 mm/px is in the 0.1-0.3 mm range (own estimate). The main costs are calibration effort and the dark, rough, fibrous wood surface, which spreads the laser spot (tracheid effect).

### Cited Findings
- Low-cost line-laser triangulation systems built from off-the-shelf parts and a webcam or Pi camera exist (Strathclyde IJSSIS 2019 web-camera system; UMN 2025 Pi-based turntable scanner). The UMN project notes that calibration limits accuracy and that the autofocus lens changes the camera geometry and increases triangulation error. — [Strathclyde (Yan et al. 2019)](https://strathprints.strath.ac.uk/69000/1/Yan_etal_IJSSIS_2019_Low_cost_structured_light_based_3D_surface_reconstruction.pdf); [UMN (2025)](https://conservancy.umn.edu/items/f8d24cf9-1db6-4ee1-a7ee-f5d677a81698)
- Tracheid effect: a round laser dot on wood spreads into an ellipse along the fibres. Machining, moisture and species affect the ellipse shape. Industry sensors run a triangulation height channel and a tracheid scatter channel side by side. — [Besseau et al., J Wood Sci 2020](https://jwoodscience.springeropen.com/track/pdf/10.1186/s10086-020-01922-y); [US patent 6449036 (sensor unit for surface inspection)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6449036)
- Triangulation sensors measured dark and dense wood surfaces "imperfectly"; accuracy depended on wood density and colour, sensor position and profile shape. — [J Wood Sci (Sandak & Tanaka 2003)](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-002-0486-6.pdf)

### Inferences
- Resolution (own calculation): with a triangulation angle θ between the laser plane and the camera axis, a 1 px shift corresponds to Δz ≈ (mm/px) / tan θ. At 0.1 mm/px and θ = 30°: about 0.17 mm per pixel; at θ = 45°: 0.1 mm. Sub-pixel peak finding (centroid or Gaussian fit across the line) typically reaches 0.1-0.25 px on matte surfaces, but the fibre spread on wood will make the line wider and noisier, so plan with 0.2-0.5 mm real noise.
- For px/mm, the laser line gives the distance of the face in each frame directly. That removes the error source from the 15 mm / 3.3 % case without any extra distance sensor.
- Use a line in a separate frame or a narrow strip: the laser must not ruin the RGB image for YOLO. Options: a strip at the image edge outside the labelled area, alternating frames (laser on/off via GPIO), or a 405 nm or 650 nm laser plus a camera channel. Keep class 1 or 2 only (≤1 mW visible, blink reflex protection for class 2); avoid cheap modules without class label. Price of class 2 line laser modules is in the 5-20 EUR range (UNVERIFIED).
- Calibration: fixed-focus lens (no autofocus during the run), one-time calibration with a stepped block of known heights (e.g. 0/10/20/40 mm), then a lookup from pixel row to mm. With a fixed scan geometry, this is an afternoon's work, not a research project.
- Open-source references for code ideas: FabScan, Ciclop/Horus (BQ), various Hackaday "laser line profiler" projects. Not fetched here, so details unverified.

### Gaps
- No paper with measured depth resolution of a Pi-camera line scanner on wood was found.
- No German shop prices for labelled class 1/2 line lasers were collected.

## 5. Nail and metal detection in reclaimed wood

### Takeaway
Cameras cannot see hidden nails, and a simple, proven option at research scale is a handheld woodworking metal detector (Lumber Wizard 5, about US$150) used by hand, with the hit position read off the encoder or a tape. A DIY pulse-induction coil frame around the whole beam is possible in principle but would hardly find a single nail 20-50 mm deep in a 300 x 160 mm aperture. Several small coils along the faces (a coil array) are more realistic but are a project of their own. Industrial pass-through detectors (Mesutronic) exist for sawmills, at prices well above the budget.

### Cited Findings
- Lumber Wizard 5: under ideal conditions it detects a 3" piece of solid metal up to about 6", a large deck screw up to 4", and a medium nail up to 2-1/2" (about 63 mm); a staple up to 3/8". Prices US$149.90-149.99 (Rockler, Grizzly, Infinity Tools). — [Rockler](https://www.rockler.com/lumber-wizard-5-metal-detector-with-auto-tune); [Grizzly](https://www.grizzly.com/products/wizard-industries-lumber-wizard-5/t30587); [Infinity Tools](https://infinitytools.com/products/lumber-wizard-4-laser-line-woodworking-metal-detector)
- No German shop offer (Dictum, Feine Werkzeuge) for the Lumber Wizard 5 was found; one Belgian import listing at 501 EUR is an outlier. — [desertcart.be](https://www.desertcart.be/products/319074039-wizard-distribution-lumber-5.md)
- German woodworkers report that wall scanners (e.g. Bosch GSM 120, D-Tect) often miss nails in old wood, while a dedicated metal detector or a cheap pinpointer finds even light staples about 1 cm deep. Practice: clean, pull visible metal, then scan. — [woodworker.de forum: Metall in Altholz finden](https://www.woodworker.de/forum/threads/metall-in-altholz-finden.113440/post-740590); [woodworker.de: Nägel und Schraubenreste](https://www.woodworker.de/forum/threads/n%C3%A4gel-und-schraubenreste-in-holz-sicher-auffinden.114752/post-765158)
- A US forum user says the handheld Little Wizard is not effective on reclaimed beams; another says detection is a necessity because one nail can ruin a moulder. — [sawmillcreek.org](https://sawmillcreek.org/threads/do-metal-detectors-work.279756/)
- Industrial: I.B.H. Sägewerk uses Mesutronic METRON 05 CO (logs, after debarker) and METRON 05 D (squared timbers, smaller aperture → finer contaminants); contaminated pieces are recorded "with the exact position" and sorted out. No sizes, speeds or prices are published. — [Mesutronic](https://www.mesutronic.de/en/cutting-without-a-break-increasing-process-reliability-in-sawmills-with-metal-detectors/)
- A US patent application describes a 1-D metal line scanner over recycled wood workpieces that steers where fasteners are cut out (design, no validated results). — [USPTO 12583066](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12583066)
- DIY Arduino pulse-induction detectors: a modified PIRAT design on an Arduino Nano detects a coin at about 15 cm and larger objects at 40 cm; other Arduino PI builds reach 7-10 cm for coins and rings. An STM32 PI design claims 30 cm for a coin. No nail-specific figures were found. — [Arduino Blog](https://blog.arduino.cc/2020/10/21/minimal-metal-detector-made-with-an-arduino-and-a-coil-of-wire/); [DigiKey Maker.io STM32 PI](https://www.digikey.com/es/maker/projects/diy-sensitive-stm32-pulse-indiction-metal-detector-arduino-ide/6fae6a63084f4a448c3da41978532394); [Instructables](https://instructables.com/DIY-Simple-Sensitive-Arduino-Metal-Detector)

### Inferences
- Pass-through coil around the beam (own reasoning): a coil frame must be larger than 240 x 120 mm. A thin nail (2-3 mm diameter, 50-100 mm long) is a tiny target compared with that aperture, and sensitivity falls steeply with distance from the coil winding. Nails in the middle of the cross-section are hardest. Possible, but expect many misses unless the coil is tuned and tested carefully.
- More realistic DIY: one or more small coils (5-10 cm diameter) on spring-loaded skids that press against each face, plus the encoder for position. Each coil covers a strip about its diameter wide. This is closer to the patent's line scanner.
- Inductive proximity sensors (LJ12A3-4, about 4 mm switching distance for steel by name, general knowledge) are far too short-range for nails 20-50 mm deep.
- For a research project: start with a handheld detector, mark hits on the beam with tape or chalk (visible to the cameras → label "Metall" in the image), and record position via encoder. This also creates ground truth for any later DIY coil.

### Gaps
- No European price for Lumber Wizard 5 or comparable detectors (e.g. Garrett Pro-Pointer AT as a cheap pinpointer) was verified.
- No study on metal detection rates in reclaimed beams or on the WIn-Altholz project was found in this search.
- No price for Mesutronic or similar sawmill pass-through detectors.

## 6. Other cheap, useful sensors (moisture, ID, weight/density, climate)

### Takeaway
Worth it: a QR/barcode label per beam read by the existing cameras (almost free, solves ID and orientation), and two load cells under the roller stand for weight (with known volume → density, useful for sorting). A wood moisture meter is useful as reference data, but common Bluetooth units only export through their own app (CSV/PDF), so plan on manual or CSV transfer. A temperature/humidity sensor costs a few euros and documents measuring conditions.

### Cited Findings
- PCE-WMT 200 wood moisture meter: Bluetooth 4.0 to a smartphone app, stored values export as CSV and PDF. — [PCE Instruments](https://www.pce-instruments.com/us/measuring-instruments/test-meters/moisture-meter-pce-instruments-moisture-meter-pce-wmt-200-det_5982752.htm); [manual (manualslib)](https://www.manualslib.de/manual/847015/Pce-Instruments-Wmt-200.html?page=25)
- Laserliner DampMaster Compact Plus: Bluetooth LE 4.x to an app that converts and documents values. Wagner Orion meters use the Woodshop MC app via Bluetooth. Testo Smart Probes create reports via app. — [Laserliner info (Conrad)](https://asset.conrad.com/media10/add/160267/c1/-/de/001604363IN01/information-1604363-laserliner-dampmaster-compact-plus-moisture-meter.pdf); [Woodshop MC app](https://apps.apple.com/at/app/woodshop-mc/id1139518877); [RS: Testo Smart Probes](https://de.rs-online.com/web/p/feuchtemessgerate/2012164)
- No open protocol or SDK for raw data output was found for these devices. — same sources as above

### Inferences
- Moisture: resistance (pin) meters measure near the surface and are affected by wood species and temperature; for Altholz (usually dry, about 10-15 %) one spot reading per beam entered by hand or via CSV is enough. Automatic in-line moisture measurement is not worth the budget.
- Weight/density (own reasoning): two or four 50-200 kg load cells with HX711 amplifiers under one roller stand or a weighing cradle cost roughly 10-30 EUR (UNVERIFIED). A spruce beam 120 x 240 x 3600 mm (about 0.104 m³) at about 450 kg/m³ weighs about 47 kg. Density = mass / volume, with volume from the laser-line cross-section and encoder length. Density helps separate species and rotten or insect-damaged beams. Hand pushing makes dynamic weighing noisy; weigh while the beam rests still.
- Beam ID: print a QR code or ArUco marker on a label stapled or tacked to the end face or a side face. The cameras read it with OpenCV; costs only labels. It also gives orientation (which face is "A").
- Temperature/humidity (e.g. BME280 or SHT31 on I2C, a few euros, UNVERIFIED price): document conditions for moisture readings and camera exposure.

### Gaps
- No verified German prices for HX711 load-cell kits, BME280/SHT31 boards, or Bluetooth wood moisture meters.
- No published Altholz study on density as a sorting criterion was looked up here.
