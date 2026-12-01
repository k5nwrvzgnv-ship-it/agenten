# Comparable builds: low-cost / DIY / academic multi-camera scanners for timber, and the software side (as of 01.12.2026)

Scope note: about 23 searches and fetches. Primary sources where possible (Raspberry Pi documentation, FNR final report, OpenScan blog, PMC paper). Items marked **[unverified]** come from my background knowledge or from search snippets I could not open. Items marked **[inference]** are my own calculations or conclusions, not taken from a source.

## 1. Academic and low-cost wood / lumber / reclaimed-timber scanning rigs

### Takeaway
I found no published low-cost (Raspberry Pi or webcam) four-sided scanner for beams or boards that reports cost, resolution and accuracy. Academic work splits into three groups: (a) industrial line-scan setups used to collect datasets, (b) smartphone, photogrammetry or laser inventories of reclaimed timber, and (c) German Altholz projects that either use commercial industrial scanners (MiCROTEC Goldeneye) or non-imaging sensors (NIR). A hand-pushed four-camera demonstrator for reclaimed beams would fill a real gap. The HNEE's own WIn-Altholz project is the obvious prior work to cite and to set apart from.

### Cited Findings
**German Altholz projects**
- WIn-Altholz (FNR joint project, coordinated by HNE Eberswalde) built a *portable NIR hand scanner*. Its purpose is to sort Altholz into categories A I vs. A II–A IV, meaning detection of wood-preservative contamination. It does not detect visual defects. Partners: HNEE (index, scanner test, RPC), Fraunhofer IAP, TH Wildau (housing), IMACS GmbH (scanner), Senorics GmbH (NIR sensor), Kreiswerke Barnim/BDG — [FNR Schlussbericht 2220HV044C](https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf)
- WIn-Altholz result: about 75 % of samples correctly classified as treated/untreated. Of the 25 % wrong, about two thirds were false negatives (preservative present but not detected). A SIMCA one-class model reached only 63 %. The NIR sensor supplier went insolvent, so the hardware is no longer available and no short-term commercialisation is expected. Other problems were long lead times for spare parts, housing manufacturing issues, and the NIR lamps overheating the sensor in field tests — [FNR Schlussbericht](https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf)
- The WIn-Altholz reuse index assesses massive Altholz by wood features ("Äste, Risse, Krümmung etc."), fungal and insect attack, and DIN 4074-1/-5 criteria. In the project these are recorded *manually*, so an optical defect scanner could feed this index — [FNR Schlussbericht](https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf); project page [HNEE](https://www.hnee.de/forschung/forschungsprojekte/wiederverwendung-verwertungsindex-altholzmaterial)
- TU Braunschweig (IBHolz, "Recycling for Re-Use", FNR) machine-graded 243 cross-sections from dismantled roof structures with the industrial multi-sensor scanner MiCROTEC Goldeneye. They used a commercial scanner, not a self-built rig — [TU Braunschweig](https://www.tu-braunschweig.de/ibholz/aktuelles/maschinelle-sortierung-von-altholz-im-rahmen-des-forschungsprojektes-recycling-for-re-use)
- Uni Kassel runs a project on AI-supported condition analysis of existing timber structures. It detects cracks with deep learning, analyses them geometrically, integrates them into 3D models, and aims to find intact partial cross-sections for reuse. The page describes an ongoing project with no published hardware or results — [Uni Kassel](https://www.uni-kassel.de/fb14bau/en/institute/institut-fuer-konstruktiven-ingenieurbau-iki/bauwerkserhaltung-und-holzbau/forschung/aktuelle-forschungsprojekte/ki-gestuetzte-zustandsanalyse-von-holztragwerken-im-bestand-mit-deep-learning.html)
- RAW (Wood K plus, Austria, Horizon Europe EIC Pathfinder, 2024–2027) has a timber track that develops non-destructive testing and assessment methods for Altholz, "from scan to digital twin" — [Wood K plus](https://wood-kplus.at/en/vom-scan-zum-digitalen-zwilling-wie-raw-altholz-neu-denkt/)

**Reclaimed-timber inventories (international)**
- A 2024 *Construction and Building Materials* paper inventoried 36 reclaimed timber pieces and scanned each structurally adequate member with a smartphone app. It notes that embedded nails restrict machining and uses a face-marking system to identify faces — [CBM 416 (2024) 135096, PDF](https://www.shareyourgreendesign.com/wp-content/uploads/2024/02/text-5.pdf)
- A digital framework for robotic processing of reclaimed barn beams uses 3D laser scanning to capture geometric variation, cut-outs and material inconsistencies, and stores them in a database — [proceedings.com PDF](https://www.proceedings.com/content/080/080513-0428open.pdf)
- A 2024 *Engineering Structures* paper grades reclaimed structural timber visually by the geometry of artificial holes (e.g. bolt and nail holes) and finds that a simple conditional model performs about as well as ML — [ScienceDirect S0141029624017802](https://www.sciencedirect.com/science/article/pii/S0141029624017802)
- ISPRS Annals 2025: an end-to-end AI pipeline for knot detection and structural grading of historic timber. It states that automated visual grading of aged timber "remains a less developed area" — [ISPRS Annals X-M-2-2025](https://isprs-annals.copernicus.org/articles/X-M-2-2025/267/2025/isprs-annals-X-M-2-2025-267-2025.pdf)
- ISPRS Archives 2026: a smartphone app prototype that estimates knottiness automatically to infer strength and grading class of aged heritage timber for BIM — [ISPRS Archives XLIX-B1-2026](https://isprs-archives.copernicus.org/articles/XLIX-B1-2026/559/2026/) (seen only as a search listing)

**Board-scanning rigs and datasets (new timber)**
- Kodytek, Bodzas, Bilik (2022) built a large dataset of 20,276 sawn-timber images covering 10 defect types. They used a trilinear JAI line-scan camera (3 × 4096 px per line, 66 kHz) at 9.6 m/s, with a field of view 15 cm wide on boards up to 500 cm long. Lesson: third-party software offered no trigger, so they captured continuously and got "many images of an empty conveyor or a partly captured surface" — [PMC9277195](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9277195/)
- **[inference]** 150 mm / 4096 px ≈ 0.037 mm/px across the board, if the full line covers the 15 cm. The paper does not state this value.
- An IEEE paper (2001), "An approach for automated inspection of wood boards", describes a pilot real-time system that inspects all four faces of a board with standard *area-scan* cameras and a PC with an off-the-shelf frame grabber, and classifies biological and mechanical defects — [IEEE 959166](https://ieeexplore.ieee.org/document/959166/) (abstract only via search snippet; full text, speed and accuracy not retrieved; **old**)
- USDA Forest Service (Conners et al., 1990s) built a machine vision system for grading rough hardwood lumber, with histogram-based segmentation independent of species — [SRS ja_conners006](https://www.srs.fs.usda.gov/pubs/ja/ja_conners006.pdf) (**old**)
- Industry overview: commercial four-face systems use banks of cameras per face, and the narrow edges needed extra (halogen) lighting — [A3 / automate.org](https://www.automate.org/vision/industry-insights/machine-vision-activities-in-the-wood-industry) (**older article**)
- A low-cost portable spectrometer for wood defects (knots, decay, resin pockets, reaction wood) reached only 58 % (VIS) and 74 % (NIR) accuracy, versus commercial sensors — [Sensors 2020, 20(2):545](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7014491/)
- A GitHub project runs YOLOv8n-seg on a Raspberry Pi (Pi camera or USB webcam) for wood-surface defects (holes, scratches), with ONNX Runtime. It has no conveyor and no metric output — [GitHub Ferasmohamed77/wood-defect-segmentation](https://github.com/Ferasmohamed77/wood-defect-segmentation)
- A non-wood conveyor template: Raspberry Pi 4 + Pi Camera, white LED, OpenCV, T-slot aluminium frame, camera arch and optical presence sensors — [GitHub tap-cap inspection](https://github.com/sridarshanaanand16-glitch/End-to-End-Intelligent-Vision-System-for-Automated-Product-Assembly-Defect-Detection-and-Segregation)

### Inferences
- In the Altholz context, the novelty of the HNEE demonstrator is *optical, metric defect mapping on all four faces of reclaimed beams with cheap hardware*. WIn-Altholz (NIR, contamination) and Braunschweig (Goldeneye, strength grading) do not cover this. Suggested framing for the TU tender: "the visual-feature input that the WIn-Altholz index currently records by hand".
- WIn-Altholz lesson for the design: avoid single-source special hardware (the NIR sensor vendor went insolvent). Raspberry Pi cameras and standard aluminium profiles are a good choice here.
- Kodytek lesson: use a presence or position trigger (light barrier or encoder), not free-running capture.
- Reclaimed-specific defects (nail holes, old joinery, weathering, metal) are under-represented in public datasets. The HNEE data itself is a research contribution.

### Gaps
- No academic paper found with a Raspberry Pi, webcam or USB-camera four-sided board or beam scanner that reports cost (EUR), px/mm and accuracy. FPInnovations, Luleå (LTU), TU Dresden, TU Wien and US FPL low-cost prototypes did not surface. LTU and FPL mostly publish on industrial CT, laser and tracheid scanners (not checked in this pass).
- Full text of the 2001 IEEE four-face pilot system (speed, resolution, accuracy) not retrieved.

## 2. DIY multi-camera Raspberry Pi rigs (OpenScan, Pi3DScan, body scanners): trigger, transfer, power, lessons

### Takeaway
Multi-Pi rigs work reliably with a simple network broadcast trigger (UDP), which gives about ±5 ms. This is enough for stop-and-shoot but not for imaging a moving beam. Their main pain points are file transfer, inconsistent per-node configuration, auto exposure and white balance differing between cameras, cabling and voltage drop. For four cameras, these problems are small if handled from the start.

### Cited Findings
- OpenScan multi-camera prototype (blog, 24.02.2026). Hardware: 12 nodes, each a Raspberry Pi Zero 2 with an Arducam IMX519 16 MP autofocus camera; master is a Pi 4 (2 GB). Trigger: one UDP broadcast, captures within ±5 ms across nodes. GPIO trigger over USB-C cables is planned and was stable over 3 m cables and 20 m total. Power under 30 W for 12 nodes (about 2 W per node, about 10 W master). Data: uncompressed YUV420, about 22 MB per image, about 300 MB per capture. Converting YUV to JPEG on a Pi Zero takes 15–20 s per image. Transfer is so far manual (planned: sequential to a NAS when idle). Open issues: WiFi reliability, sensor consistency between cameras, whether pose calibration stays stable — [OpenScan blog](https://blog.openscan.eu/posts/prototype-openscan-multi-camera-rig/)
- OpenScan Multivid devlog: provision every node identically (e.g. with Ansible), because small package or setting differences cause confusing behaviour. Lock exposure, gain, white balance and focus, otherwise the angles look different — [OpenScan Multivid devlog 1](https://blog.openscan.eu/posts/multivid-devlog-1/)
- Open-source full-body scanner (Garsthagen 2014): the Pi camera has no mechanical shutter, so a network (UDP) broadcast fires about 100 units "at essentially the same moment" — [3dbodyscanning.org 2014](https://www.3dbodyscanning.org/cap/papers/2014/14174_45garsthagen.pdf) (**old**, Pi camera v1)
- Pi3DScan-derived design (Oulu thesis): 96 Raspberry Pi 3 with Camera v1.1, 4 per pole. Wiring and voltage drop on longer cables were problems — [Oulu thesis (Poikajärvi)](https://oulurepo.oulu.fi/bitstream/handle/10024/13608/nbnfioulu-201911223168.pdf) (**2019**)
- 48-camera Pi 4 booth (2024): the builder lists more precise triggering as the main next step — [bobbydyer.com](https://bobbydyer.com/2024/12/17/figure-fusion-3d-scanning/)
- A 2023 study with Pi cameras had no hardware sync and matched frames via NTP-synchronised timestamps, with worst-case skew of one frame (33 ms at 30 fps) — [arXiv 2410.20256](https://arxiv.org/pdf/2410.20256)

### Inferences
- For 4 cameras: use wired Ethernet with a small switch (PoE HAT optional), not WiFi. Use one Pi per camera, or two Pi 5 with two CSI ports each. Copy JPEG or PNG files to the Mac after each beam, or push them over HTTP. Encode JPEG on Pi 4/5-class boards, not Pi Zero.
- Fix exposure, gain, white balance (AWB gains), focus and colour settings per camera and store them in a config file. Use a grey or colour target in the field of view for colour consistency between faces.
- Provision all nodes from one script (Ansible or a shell script plus a systemd unit) so the four nodes stay identical.

### Gaps
- No cost per node published by OpenScan. **[unverified, background knowledge]** Approximate German retail prices 2025/26: Raspberry Pi 5 (4 GB) about 60–75 EUR after the 2025 price increases; Camera Module 3 about 25–35 EUR; HQ Camera about 55–60 EUR; Global Shutter Camera about 50–60 EUR; 6–16 mm C-mount lenses about 25–60 EUR. Check current shop prices (e.g. Berrybase, Reichelt) before budgeting.

## 3. Line-scan-like imaging with area cameras (strip image of a moving beam), stitching and pitfalls

### Takeaway
Industry does "line scan with area cameras" by triggering frames from an encoder or presence sensor and placing them by position. A global shutter plus short strobed exposure avoids rolling-shutter skew and blur. With hand-pushed beams and cheap rolling-shutter cameras, stop-and-shoot (or encoder-triggered capture with a global-shutter camera) is far more robust than feature-based stitching on repetitive wood grain.

### Cited Findings
- IDS offers a "line scan mode" that turns an area-scan camera into a line-scan substitute with per-line triggering (up to 9.4 kHz) — [IDS tech article](https://en.ids-imaging.com/kb-article/tech-article-linescan-mode.html)
- Encoder practice (Balluff): an incremental encoder on the conveyor triggers the camera, typically one pulse per line. If the conveyor stops, the trigger stops, and the trigger must stay active until the last image block arrives — [Balluff BVS CA docs](https://assets.balluff.com/documents/DRF_957345_AA_000/UseCases_section_line_scan.html)
- The programmed exposure must be shorter than the minimum interval between trigger pulses, otherwise triggers are missed — [Vision Systems Design, Line scan fundamentals part 2](https://vision-systems.com/factory/article/55267515/fundamentals-of-line-scan-imaging-part-2-how-to-apply-it-to-machine-vision-applications)
- AIT xposure1M: an FPGA synchronises an area sensor with object motion and strobed LEDs, stitches the scans into a continuous stream, and corrects "venetian blind" shading artefacts in-camera — [AIT factsheet](https://www.ait.ac.at/fileadmin/mc/vision_automation_control/Forschungsgruppe_HVS/xposure1M_Factsheet-UA.pdf)
- A Cognex patent covers stitching 2D area-scan images taken through a gap in a conveyor. It stresses that aligning object motion and acquisition timing is critical — [Justia patent 12361617](https://patents.justia.com/patent/12361617)
- Rolling-shutter sensors read line by line and distort or skew fast-moving objects. The Raspberry Pi Global Shutter Camera (Sony IMX296, 1456 × 1088 px, C/CS-mount) avoids this and supports exposures down to about 30 µs with enough light — [pi3g](https://pi3g.com/tearing-and-artifacts-in-your-moving-images-and-videos-use-the-global-shutter-camera/); [Raspberry Pi GS camera docs](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html); [Hackster](https://www.hackster.io/news/raspberry-pi-s-new-global-shutter-camera-aims-to-fix-rolling-shutter-artifacts-for-computer-vision-24d4dd0c7981)
- Area scan suits discrete parts, or moving parts under strobe or fast shutter. Line scan suits continuous material with an encoder — [Roboflow comparison](https://roboflow.com/comparison/line-scan-vs-area-scan)
- Encoders, mounts, lighting and frame grabbers can cost more than the sensor — [Programming Insider](https://programminginsider.com/area-scan-vs-line-scan-cameras-on-a-moving-production-line/)

### Inferences (calculations, to verify on the rig)
- **Motion blur [inference]:** blur = speed × exposure. A hand push at 0.2 m/s with 1 ms exposure gives 0.2 mm = 2 px at 0.1 mm/px. For ≤ 1 px, exposure must be ≤ 0.5 ms, which needs strong LED light (several thousand lux on the face) or a strobe.
- **Rolling shutter [inference / unverified]:** Camera Module 3 and HQ Camera are rolling-shutter sensors. Full-frame readout takes on the order of tens of ms **[unverified]**. During that time a beam at 0.2 m/s moves several mm, giving shear in the image. Continuous capture would therefore need the GS camera (low resolution) or a short strobe synchronised to a readout window. Stop-and-shoot avoids both problems.
- **"Slit-scan" with a central row band [inference]:** using only the central band of each frame reduces perspective and lens distortion and keeps the effective distance nearly constant. Combined with encoder positions, frames can be placed without feature matching. Feature-based stitching on fine, repetitive grain and on uniform planed faces is error-prone. If used at all, use it only as a sub-mm refinement around the encoder estimate (e.g. phase correlation restricted to ± a few mm).
- **Perspective at edges / varying distance [inference]:** with a normal (entocentric) lens at working distance D, a surface displaced by ΔD changes scale by ΔD/D. Example: D = 300 mm and a beam 10 mm thinner than assumed gives a 3.3 % scale error, which is about 8 mm over a 240 mm face. This is the same problem as today's iPhone "assumed distance". Mitigations:
  - Reference two faces mechanically (beam pressed against the fence and lying on the rollers, so those faces sit at a fixed distance).
  - Measure the other two faces' distance (cheap ToF/laser distance sensor or calipers entered per beam).
  - Or put a scale bar or ChArUco strip in-plane.
- **Telecentric lenses [inference]:** these remove the scale-with-distance effect, but the field of view is limited to the lens front diameter, so they cannot cover a 240 mm face cheaply. Not realistic for the budget.

### Gaps
- No Raspberry Pi or hobby project found that builds strip images of a moving board from area-camera frames (slit-scan/conveyor). Exact IMX708/IMX477 readout times not retrieved from a primary source.

## 4. Camera calibration and metric measurement (ChArUco, homography, accuracy)

### Takeaway
OpenCV ChArUco calibration plus a per-face plane homography is the standard, well-supported route. ChArUco corners are more accurate than plain ArUco marker corners. Pixel reprojection error does not translate directly into mm accuracy. The mm accuracy must be validated against a known length on the real rig. The dominant error for beams is not the calibration but the unknown distance of each face.

### Cited Findings
- OpenCV recommends calibrating with ChArUco corners, which are "much more accurate in comparison to the marker corners". The calibration function returns reprojection error in pixels — [OpenCV docs: Calibration with ArUco and ChArUco](https://docs.opencv.org/5.0/tutorials/objdetect/aruco_calibration/aruco_calibration.html)
- Conversion rule from a surgical digital-twin paper: calibration error (mm) / RPE (px) = camera-to-board distance (mm) / focal length (px) — [arXiv 2211.11863 (Twin-S)](https://arxiv.org/pdf/2211.11863)
- A user reported a reprojection error of 0.15 px but still saw mm-level offsets in simulation. A low RPE alone does not guarantee metric accuracy — [OpenCV forum](https://forum.opencv.org/t/opencv-charuco-detection-off-by-a-few-mm-in-simulation/23488)

### Inferences
- **[inference]** Example: RPE 0.2 px, distance 300 mm, focal length about 3,000 px gives a calibration contribution of about 0.02 mm. This is small compared to the distance-induced scale error (a few %, see section 3) and to label-boundary uncertainty (1–3 px).
- **Recommended procedure [inference]:**
  1. Calibrate intrinsics and distortion per camera once, with a printed ChArUco board on a rigid plate, at many poses, with lenses fixed and focus taped.
  2. Per face, compute a homography from a ChArUco or scale strip lying in the face plane at the reference distance.
  3. Correct the scale per beam by D_ref / D_actual from the measured distance.
  4. Validate with a steel rule or gauge blocks at three positions. Report px/mm and mm error.
- About 0.1 mm/px over a 240 mm face needs about 2,400 px across the face **[inference]**. Camera Module 3 (12 MP, 4608 × 2592) or HQ Camera (12.3 MP) can reach this per face, 0.05–0.1 mm/px depending on field of view. The GS camera (1456 px) reaches only about 0.16 mm/px across a 240 mm face. Specs: [Raspberry Pi camera docs](https://www.raspberrypi.com/documentation/accessories/camera.html); [GS camera docs](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html)
- Autofocus (Camera Module 3 has PDAF/CDAF) must be locked to a fixed lens position after calibration, otherwise the intrinsics change.

### Gaps
- No source found with a measured mm-accuracy budget for ChArUco homography at about 0.1 mm/px on wood. This must be measured on the rig.

## 5. Synchronisation and software (Picamera2/libcamera, network trigger, time sync, naming, web-app integration)

### Takeaway
For stop-and-shoot, a network command (UDP, MQTT or simple HTTP) to four Pis is sufficient (about ±5 ms). Since 2025, Raspberry Pi's libcamera has *software camera synchronisation*: sub-ms frame alignment, also across Pis, with no wires. It needs NTP/PTP clock sync, a fixed framerate below the mode maximum, and is meant for streams, not single stills. For true hardware triggering from an encoder or microcontroller, only the Global Shutter Camera's XTR input is documented (1.8 V, requires removing an SMD resistor).

### Cited Findings
- Software camera synchronisation works with all Raspberry Pi camera modules (and third-party modules whose drivers implement frame duration control). No soldering is needed. One camera acts as *server* and broadcasts timing messages (default once per second). *Clients* adjust their frame timing. The server runs a set number of frames (default 100) before the sync point. Clients should start first. All cameras must run at the same nominal framerate — [Raspberry Pi camera software docs](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- Accuracy: same-model cameras on the same Pi match to "several tens of microseconds". Across Pis, "the system clocks should be synchronised using NTP", or PTP if NTP is not precise enough. Usage: `rpicam-vid ... --sync server` / `--sync client`. Because cameras run in separate processes, 3A (auto exposure, AWB, AF) cannot be synchronised between them. The fixed framerate must stay below the mode's maximum, and frames may drop under load (counter: lower fps, `--buffer-count`) — [Raspberry Pi camera software docs](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- The sync algorithm lives in the Raspberry Pi IPA. A cross-platform "Synchronisation Layer" in libcamera is planned (ELCE 2025) — [libcamera @ELCE 2025](https://libcamera.org/entries/2025-08-25.html); patch series [patchwork.libcamera.org](https://patchwork.libcamera.org/cover/21511/mbox)
- Wired sync (XVS): HQ Camera and GS Camera can be synchronised by wire. The GS source records one extra frame. HQ and GS cannot be mixed. The GS docs recommend an external trigger source instead — [GS camera docs](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html); [camera software docs](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- GS Camera external trigger (XTR) setup:
  - Exposure = low pulse width + 14.26 µs. Frame rate = pulse rate.
  - XTR is a 1.8 V input (Pico example: 1.5 kΩ series and 1.8 kΩ to GND).
  - Hardware mod: remove R11 if Q2 is fitted.
  - Driver: `dtoverlay=imx296,always-on` plus `echo 1 > /sys/module/imx296/parameters/trigger_mode`.
  - Always set a fixed shutter. If `--gain` and `--awbgains` are not set, frames are dropped while AGC/AWB settle.
  - [GS camera docs](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html)
- Arducam offers multi-camera arrays with an external trigger mode — [Arducam external trigger](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/external-trigger/)
- Pi 5 has two camera connectors, and Picamera2 can drive two cameras at the same time — [Tom's Hardware](https://www.tomshardware.com/raspberry-pi/how-to-use-dual-cameras-on-the-raspberry-pi-5); Picamera2 manual: [RP-008156-DS](https://pip-assets.raspberrypi.com/categories/1044-raspberry-pi-ai-camera/documents/RP-008156-DS-3-picamera2-manual.pdf)

### Inferences
- **Architecture proposal [inference]:**
  - **Nodes:** two Pi 5 (two cameras each), or four cheaper Pi boards. Each runs a small Python service (Picamera2, fixed exposure, gain and white balance, locked focus) with an HTTP endpoint `/aufnahme?balken=B025&pos=0450&seite=oben`. It returns or pushes a JPEG to the Mac web app.
  - **Trigger:** the Mac (existing Python HTTP server) sends the capture command in parallel to all nodes. Or an ESP32/Pico reading the encoder or light barrier sends it. MQTT or ZeroMQ is only needed for many nodes. HTTP or UDP is enough for four.
  - **Time sync:** chrony on all nodes (store timestamps in the file metadata). PTP is only needed for continuous motion.
  - **File naming:** `<beamID>_<face>_<pos_mm>_<timestamp>.jpg` plus a JSON sidecar (camera ID, exposure, gain, calibration version, measured distance). This maps directly to the existing Galerie/Labeln pages.
- With the software-sync feature, cameras run as continuous video streams. Single high-resolution stills in stop-and-shoot mode do not need it.

### Gaps
- Exact Picamera2 API for software sync (control name, e.g. `SyncMode`) not confirmed from primary docs in this pass.
- No measured end-to-end latency for HTTP-triggered Picamera2 still capture found. **[unverified]** Typically 50–200 ms if the camera is already running in preview/still mode. Mode switches add more.

## 6. Throughput: hand-pushed stop-and-shoot vs continuous, compared to today's single-iPhone workflow

### Takeaway
No source gives timing for hand-pushed beam scanning, so the following are estimates **[inference]**. Four fixed cameras remove all rotations of the beam. That alone likely cuts per-beam time from several minutes to roughly 0.5–1.5 min for 3 m with stop-and-shoot. Continuous capture would be faster but needs global shutter or strobe plus an encoder, and the pixel count drops.

### Cited Findings
- Industrial reference: Kodytek's line-scan dataset rig ran at 9.6 m/s — [PMC9277195](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9277195/). OpenScan reports ±5 ms trigger skew and 22 MB per uncompressed image — [OpenScan blog](https://blog.openscan.eu/posts/prototype-openscan-multi-camera-rig/)

### Inferences (estimates)
- **Stop-and-shoot:**
  - Field of view along the beam about 300 mm per camera with 25 % overlap gives a step of about 225 mm. A 3 m beam then needs about 14 positions.
  - At about 2–4 s per stop (push to the mark or encoder beep, settle, trigger, about 0.2 s capture), that is about 30–60 s per beam, plus loading and unloading.
  - All four faces are captured per position: 4 × 14 = 56 images.
- **Today:** 4 faces × about 8 photos plus 3 rotations of a 3 m beam (heavy reclaimed beam, re-centring) is probably 3–6 min **[unverified estimate; measure the current workflow]**.
- **Continuous push at about 0.1–0.3 m/s:**
  - 10–30 s per 3 m beam.
  - Needs about 0.1–0.5 ms exposure, so strong LED light or strobe.
  - Needs an encoder (e.g. a measuring wheel on the beam) and a global shutter or careful rolling-shutter handling.
  - Recommended as stage 2, after stop-and-shoot works.
- Light barrier at entry and exit to start and stop a beam automatically (Kodytek lesson: avoid empty frames).

### Gaps
- No published hand-push timings for comparable rigs.

## 7. Commercial low-cost board scanners (< 20k EUR) and positioning

### Takeaway
I found no commercial optical board or beam defect scanner under 20,000 EUR. Entry-level industrial four-sided scanners (WEINIG EasyScan / Solid Scan C, MiCROTEC Goldeneye) are sold by quote only. Smartphone "lumber apps" measure stiffness (acoustics) or board feet, not surface defects. A demonstrator for about 700 EUR sits in an empty niche: reclaimed timber, low throughput, research-grade defect segmentation.

### Cited Findings
- WEINIG's entry-level line (EasyScan Lite C, Solid Scan C/S, EasyScan+ S "high performance – low investment"):
  - laser and colour cameras as standard, LED lighting
  - detects knots, pith, cracks, holes, wane, colour
  - "OptiCore AI" deep learning
  - no feed speed, resolution or price published ("price ... as individual as your requirements")
  - [WEINIG EasyScan/Solid Scan C](https://www.weinig.com/en/solid-wood/scanner-systems/easyscan-easyscan-lite/easyscan.html); [Solid Scan+ S](https://www.weinig.com/en/solid-wood/scanner-systems/solid-scan-series/solid-scan-s.html); [EasyScan Lite C](https://m.weinig.com/en/solid-wood/scanner-systems/easyscan/easyscan-rl.html)
- MiCROTEC Goldeneye is used even for Altholz research (TU Braunschweig) — [TU Braunschweig](https://www.tu-braunschweig.de/ibholz/aktuelles/maschinelle-sortierung-von-altholz-im-rahmen-des-forschungsprojektes-recycling-for-re-use)
- Mississippi State's "Smart Thumper" app (2019) estimates lumber stiffness by sound or vibration, not visual grade. NC State found errors above 2000 Hz due to the phone microphone — [MSU news](https://www.newsarchive.msstate.edu/newsroom/article/2019/02/mississippi-state-develops-smartphone-app-test-lumber); [BioResources 16(3) 5838](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2021/07/BioRes_16_3_5838_Kumar_RLMD_Assesst_Appl_Smart_Thumper_Portable_Device_Stiffness_18683.pdf)
- The "Roughcut BF" iOS app calculates board feet only — [App Store](https://apps.apple.com/app/id6785343185)
- Vendors in sawmill scanning (COMACT, Teledyne DALSA-based systems, LMI laser profilers) target mill-scale lines — [Vision Systems Design](https://www.vision-systems.com/cameras-accessories/article/16738388/vision-inspection-grades-rough-wooden-boards); [Wood Business](https://www.woodbusiness.ca/scanning-options-3644/)

### Inferences
- Positioning: industrial scanners run at 2.5–20 m/s (per the project brief, WEINIG CombiScan) and cost six figures **[unverified]**. The demonstrator offers metric defect maps of reclaimed beams at walking speed, with an open data pipeline and the HNEE label set. For glulam plants, the argument is "pre-cut triage of Altholz lamellae" upstream of their existing scanner, not a replacement.

### Gaps
- No public prices for WEINIG/MiCROTEC entry-level scanners. **[unverified]** Typically well above 100k EUR. Request a quote if the tender needs figures.
- No small-company or used-market optical scanners below 20k EUR found. A targeted search (e.g. "Holzscanner gebraucht", Nordic small-sawmill vendors) could still turn something up.
