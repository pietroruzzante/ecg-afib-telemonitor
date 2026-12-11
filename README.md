# Portable ECG device for post-operative atrial fibrillation telemonitoring

A low-cost, Arduino-based prototype that records a single-lead ECG, detects possible **atrial fibrillation (AF)** on the device itself, and sends an alert to a cloud dashboard so a clinician can follow patients remotely.

Built for my Bachelor thesis in **Biomedical Engineering** (University of Padua, 2023): *"Sviluppo di un dispositivo IoT di diagnosi assistita per il telemonitoraggio di pazienti affetti da fibrillazione atriale"* (Development of an IoT assisted-diagnosis device for the telemonitoring of patients with atrial fibrillation).

> **Research prototype, not a medical device.** The classifier was trained on synthetic data and has not been validated on patients (see [Limitations](#limitations)).

![System overview](docs/system_overview.png)

## Why this project

AF appears in roughly 30–50 % of patients in the week after cardiac surgery, for causes that are still not fully understood, and standard Holter monitors are bulky and record only for a fixed time. The idea was a small, battery-powered device that a patient can use at home, with the diagnosis computed locally and only a result flag sent over the network, which keeps the data exchange minimal and privacy-friendly.

## What the device does

1. **Acquisition.** Three electrodes feed an **AD8232** ECG front end (instrumentation amplifier, 0.5–40 Hz band-pass, lead-off detection). The **Arduino Nano 33 IoT** samples the output with its 10-bit ADC for 60 seconds.
2. **Signal processing (MATLAB prototype).** Inspired by the Pan–Tompkins approach:
   - 50 Hz **notch filter** (designed by pole/zero placement) against mains noise
   - **High-pass at 2.9 Hz** to attenuate the T wave and baseline wander
   - **Band-pass around 13 Hz**, where QRS energy concentrates (found from the power spectrum of recorded ECGs)
   - **Derivative and rectification** to emphasise the R peak
3. **R-peak detection and RR statistics (Arduino sketch).** Peaks are detected by thresholding. Because Arduino has no dynamic arrays, **mean BPM and the standard deviation of the RR intervals are updated incrementally** at every new peak instead of being computed over a stored vector.
4. **Classification (Arduino sketch).** A single **perceptron** (a linear function followed by a sigmoid) takes `[RR standard deviation, mean BPM]` and outputs a score between 0 and 1 (above 0.5 means possible AF). Training is done offline in MATLAB; only the learned weights and bias go into the firmware, so no ML runtime is needed on the microcontroller.
5. **Output.** A 16×2 LCD guides the patient through the steps. The diagnosis flag is sent through **Arduino IoT Cloud** (Wi-Fi, AES-256 transport) to a dashboard where each patient has a green or red LED.

The MATLAB code implements the whole chain (acquisition, filtering, R peaks, RR statistics, diagnosis). The Arduino sketch in this repository implements the peak detection, the running RR statistics, the perceptron, the LCD interface and the IoT Cloud alert.

The decision features follow the thresholds of *Ahmed & Zhu, "Early Detection of Atrial Fibrillation Based on ECG Signals", Bioengineering 2020*: higher average heart rate and a larger RR variability (std above about 0.12 s) in AF. The clinical motivation comes from *Echahidi et al., "Mechanisms, Prevention, and Treatment of Atrial Fibrillation After Cardiac Surgery", J Am Coll Cardiol 2008*.

## Signal processing in practice

Each stage of the pipeline applied to a real recording from the prototype (raw ECG on top, then notch, high-pass, band-pass, derivative, rectified signal):

![Pipeline stages](docs/images/pipeline_stages.png)

Final processed signal (top) and detected R peaks on the original ECG (bottom):

![R-peak detection](docs/images/r_peak_detection.png)

50 Hz notch filter magnitude response:

![Notch filter](docs/images/notch_filter_50hz.png)

## Classifier

The perceptron separates the two classes in the (RR standard deviation, mean BPM) plane. Training used a **70 / 15 / 15** train / validation / test split of 1,500 samples and reached **94.9 % overall accuracy on that dataset**.

| Confusion matrices (train, validation, test, all) | Decision boundary |
|---|---|
| ![Confusion matrices](docs/images/confusion_matrices.png) | ![Decision boundary](docs/images/decision_boundary.png) |

## Hardware

| Part | Role |
|---|---|
| Arduino Nano 33 IoT | Microcontroller with Wi-Fi/Bluetooth (u-blox NINA-W10) |
| SparkFun AD8232 breakout | ECG analog front end |
| 16×2 LCD (4-bit parallel) | User interface |
| 9 V battery + two AMS1117 regulators | Power (5 V and 3.3 V rails) |

| 3D model of the enclosure | Prototype internals |
|---|---|
| ![3D model](docs/images/device_3d_model.png) | ![Internals](docs/images/prototype_internals.png) |

Circuit schematic:

![Schematic](docs/images/circuit_schematic.png)

## Cloud dashboard and MATLAB output

| Arduino IoT Cloud dashboard (LED per patient) | MATLAB prototype output |
|---|---|
| ![Dashboard](docs/images/iot_dashboard.png) | ![MATLAB output](docs/images/matlab_output.png) |

## Repository structure

```
matlab/
  acquire_and_diagnose.m       # acquisition from Arduino, filtering, R peaks, RR stats, rule-based diagnosis, plots
  acquisition_snippet.m        # minimal acquisition example
training/
  generate_dataset_and_train.m # synthetic dataset generation and perceptron training (MATLAB toolbox)
  perceptron_check.m           # hand-evaluation of the trained weights
  myNeuralNetworkFunction.m    # auto-generated function from an alternative MATLAB network experiment
  trainingDataset.mat          # the 1,500-sample synthetic training set
firmware/afib_monitor/
  afib_monitor.ino             # final Arduino sketch (processing, perceptron, LCD, IoT Cloud)
docs/
  system_overview.svg / .png   # architecture diagram
  images/                      # figures from the thesis
```

The code is kept as it was used during the thesis, including some commented-out experiments.

## How to run

**MATLAB prototype** (needs the *MATLAB Support Package for Arduino*): connect an Arduino Uno with the AD8232 output on pin `A3`, set the serial port in `matlab/acquire_and_diagnose.m`, and run it. It records the ECG, filters it, finds the R peaks and shows the result.

**Standalone device**: open `firmware/afib_monitor/afib_monitor.ino` in the Arduino IDE, install `ArduinoIoTCloud`, `Arduino_ConnectionHandler` and `LiquidCrystal`, fill in the Wi-Fi credentials (left empty on purpose) and create a matching Thing with a boolean `diagnosi` property in Arduino IoT Cloud.

## Limitations

- **Synthetic training data.** The 1,500 training samples were generated from the BPM and RR-variability distributions reported in the reference study, not recorded from patients. The 94.9 % accuracy therefore describes performance on that synthetic data and is **not a clinical result**.
- **Two features only.** Mean heart rate and RR variability do not separate AF from other irregular rhythms. A natural next step is a non-linear model trained on public annotated ECG databases (for example PhysioNet).
- **No streaming.** Arduino IoT Cloud updates variables about once per second, too slow to send the full ECG, so only the diagnosis flag is transmitted.
- **Power.** The circuit draws about 220 mA; with a 9 V alkaline battery that is roughly 50 measurements per battery.
- **Embedded constraints.** Static arrays on Arduino forced the incremental computation of mean and standard deviation.

## Skills this project shows

Biomedical signal processing (filter design, spectral analysis, QRS detection), embedded firmware (C/C++ on Arduino), a small ML classifier trained offline and deployed on a microcontroller, IoT integration, and hardware prototyping.

## License

MIT, see `LICENSE`. The thesis figures are my own work, except that the diagrams reproduced from third-party papers and datasheets have been left out of this repository.
