# Body-Centric AI-IoT Safety Network (Simulated Prototype)

Software prototype of a predictive, adaptive and secure body-centric safety network for women and children, designed around connectivity constraints in Jharkhand. Sensor data is simulated; no hardware is deployed.

## Architecture

    wrist node + pendant node (accelerometer) + heart rate
                    |
            phone hub (GPS, windowing, features)
                    |
        Random Forest activity classifier (walk, run, fall, struggle, panic)
                    |
        adaptive risk engine (per-user baseline, profiles, geofence, corridor)
                    |
        AES-GCM sealed packets, per-device keys, replay protection
                    |
        store-and-forward buffer, SMS fallback for alerts when link is down
                    |
                  server

## Files

- simulator.py: synthetic 50 Hz two-node sensor windows with per-person variation
- features.py: 18 window features across both nodes
- train.py: trains and evaluates the classifier
- adaptive.py: personal heart-rate baseline (EWMA), child and woman profiles, flagged zones, safe corridor, hysteresis and alert latch
- security.py: HKDF per-device keys, AES-GCM, sequence-based replay rejection
- hub.py: hub with bounded offline buffer, SMS fallback, server receiver
- demo.py: two scenarios plus tamper and replay checks

## Run

    pip install -r requirements.txt
    python train.py
    python demo.py

## Design decisions

- Baseline updates only on low-risk walking windows, so an attack cannot poison the personal baseline.
- Heart-rate contribution is skipped while running, to avoid false alarms from normal exertion.
- Woman profile needs two consecutive high-risk windows (falls bypass this); child profile alerts on one window and also watches distance from the school-home corridor.
- Alerts latch until six calm windows pass, and warnings hold for three windows, to stop alert flapping.
- Packets carry a sequence number authenticated inside the AES-GCM payload; the device id is bound as associated data.

## Limitations

- All sensor data is synthetic, so classifier accuracy on it is not evidence of real-world performance. Next step is training on SisFall or MobiAct and testing with a real ESP32 and MPU6050.
- The master secret in demo.py is a placeholder; a real deployment needs provisioning and key rotation.
- Zone coordinates and routes are illustrative.
