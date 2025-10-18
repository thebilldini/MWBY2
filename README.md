# MWBY2 Switch Controller

A Python script that controls 2 switches with timed ON/OFF cycles on a Raspberry Pi. Each switch operates on a 15-minute cycle with audio notifications and GPIO pulse control.

## Features

- Automated 15-minute timer cycles for 2 switches
- Audio notifications when switches turn ON
- GPIO pulse control (1000ms HIGH pulses)
- Clean startup and shutdown
- Systemd service support for auto-start
- Timestamped logging of all actions

## Hardware Requirements

- Raspberry Pi (any model with GPIO)
- 2 relay modules or switches to control
- Jumper wires for GPIO connections
- Audio output (3.5mm headphones/speakers for Pi 3B+)

## Wiring Diagram

Connect GPIO outputs to your relay modules or switch control inputs:

```
GPIO 18 → Switch 1 "ON" control
GPIO 19 → Switch 1 "OFF" control  
GPIO 20 → Switch 2 "ON" control
GPIO 21 → Switch 2 "OFF" control
```

Each GPIO pin sends a 1000ms HIGH pulse when activated.

## Timer Sequence

**30-minute repeating cycle:**
- **0 min:** Sound1 + Switch 1 ON (GPIO 18 pulse)
- **15 min:** Switch 1 OFF (GPIO 19 pulse)
- **15 min:** Sound2 + Switch 2 ON (GPIO 20 pulse)  
- **30 min:** Switch 2 OFF (GPIO 21 pulse)
- **Repeat cycle...**

## Software Setup

### 1. Run Setup Script (on Raspberry Pi)

```bash
chmod +x setup.sh
bash setup.sh
```

### 2. Manual Installation

```bash
# Create sounds directory
mkdir sounds

# Install dependencies
sudo apt update
sudo apt install python3-pygame python3-rpi.gpio

# Or use pip
pip3 install pygame RPi.GPIO
```

### 3. Add Sound Files

Place your sound files in the `sounds` directory:

```
sounds/
├── sound1.wav  (plays when Switch 1 turns ON)
└── sound2.wav  (plays when Switch 2 turns ON)
```

Supported formats: WAV, MP3, OGG

## Usage

### Run the Script

```bash
python3 gpio_sound_player.py
```

If you get permission errors:

```bash
sudo python3 gpio_sound_player.py
```

### Operation

- Script starts immediately with first action (Switch 1 ON)
- Timer automatically cycles every 15 minutes
- Audio plays when switches turn ON (not when they turn OFF)
- Press Ctrl+C to exit cleanly

## Configuration

### Change GPIO Pins

Edit the pin assignments in `gpio_sound_player.py`:

```python
self.switch1_on_pin = 18   # Switch 1 ON signal
self.switch1_off_pin = 19  # Switch 1 OFF signal
self.switch2_on_pin = 20   # Switch 2 ON signal  
self.switch2_off_pin = 21  # Switch 2 OFF signal
```

### Change Timer Duration

Edit the cycle duration in `gpio_sound_player.py`:

```python
self.cycle_duration = 15 * 60  # 15 minutes in seconds
```

### Change Pulse Duration

Edit the GPIO pulse duration in `gpio_sound_player.py`:

```python
self.pulse_duration = 1.0  # 1000ms pulse duration
```

## Troubleshooting

### Common Issues

1. **Permission Denied**: Run with `sudo`
2. **GPIO Already in Use**: Make sure no other GPIO programs are running
3. **No Sound**: Check audio output settings and file paths
4. **Module Not Found**: Install missing dependencies
5. **Wrong Timing**: Check system clock is correct

### Test Audio

```bash
# Test audio output
speaker-test -t sine -f 1000 -l 1

# Test with a WAV file
aplay /usr/share/sounds/alsa/Front_Right.wav

# Test pygame audio
python3 -c "import pygame; pygame.mixer.init(); print('Audio initialized successfully')"
```

### Test GPIO Output

```bash
# Test GPIO manually
python3 -c "
import RPi.GPIO as GPIO
import time
GPIO.setmode(GPIO.BCM)
GPIO.setup(18, GPIO.OUT)
GPIO.output(18, GPIO.HIGH)
print('GPIO 18 HIGH')
time.sleep(1)
GPIO.output(18, GPIO.LOW)
print('GPIO 18 LOW')
GPIO.cleanup()
"
```

## GPIO Pin Reference

| Function | GPIO Pin | Physical Pin |
|----------|----------|--------------|
| Switch 1 ON | 18 | 12 |
| Switch 1 OFF | 19 | 35 |
| Switch 2 ON | 20 | 38 |
| Switch 2 OFF | 21 | 40 |

## License

This project is open source. Feel free to modify and use as needed.

## Future Enhancements

- Web interface for manual control
- Different timer patterns
- More switches/relays
- MQTT integration for remote monitoring
- LED status indicators
- Configuration file support