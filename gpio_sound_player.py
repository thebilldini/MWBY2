#!/usr/bin/env python3
"""
MWBY2 Timer Controller - Fan and Snow
Controls Fan and Snow with timer-based ON/OFF cycles
Each device has separate ON and OFF GPIO pins
Plays sounds when devices turn ON

Required libraries:
- RPi.GPIO (for Raspberry Pi GPIO control)
- pygame (for sound playback)

Hardware Setup:
- 4 GPIO output pins for Fan and Snow control
- Audio output for sound notifications
"""

import RPi.GPIO as GPIO
import pygame
import time
import os
import sys
from datetime import datetime, timedelta

class SwitchController:
    def __init__(self):
        # GPIO pin configuration for switch control (BCM numbering)
        self.fan_on_pin = 18       # Fan ON signal
        self.fan_off_pin = 19      # Fan OFF signal
        self.snow_on_pin = 20      # Snow ON signal  
        self.snow_off_pin = 21     # Snow OFF signal
        
        # Sound file paths
        self.sound_files = [
            'sounds/sound1.wav',  # Plays when Fan turns ON
            'sounds/sound2.wav'   # Plays when Snow turns ON
        ]
        
        # Timer settings
        self.cycle_duration = 3 * 60  # 3 minutes in seconds
        self.pulse_duration = 1.0      # 1000ms pulse duration
        
        # Initialize pygame mixer for sound playback
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Setup GPIO
        self.setup_gpio()
        
        # Load sound files
        self.load_sounds()
        
        # Timer state
        self.current_state = 0  # 0=Fan ON, 1=Fan OFF, 2=Snow ON, 3=Snow OFF
        self.last_action_time = datetime.now()
        
        print("MWBY2 Switch Controller initialized!")
        print(f"Fan: ON=GPIO{self.fan_on_pin}, OFF=GPIO{self.fan_off_pin}")
        print(f"Snow: ON=GPIO{self.snow_on_pin}, OFF=GPIO{self.snow_off_pin}")
        print(f"Cycle duration: {self.cycle_duration/60} minutes")
        print("Starting immediate first cycle...")
        print("Press Ctrl+C to exit")
    
    def setup_gpio(self):
        """Configure GPIO pins for Fan and Snow output"""
        GPIO.setmode(GPIO.BCM)  # Use BCM pin numbering
        
        # Setup all pins as outputs, initially LOW
        pins = [self.fan_on_pin, self.fan_off_pin, 
                self.snow_on_pin, self.snow_off_pin]
        
        for pin in pins:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.LOW)
            print(f"Configured GPIO {pin} as output (LOW)")
    
    def load_sounds(self):
        """Load sound files and verify they exist"""
        self.sounds = []
        
        # Create sounds directory if it doesn't exist
        if not os.path.exists('sounds'):
            os.makedirs('sounds')
            print("Created 'sounds' directory. Please add your sound files:")
            for i, sound_file in enumerate(self.sound_files):
                print(f"  {i+1}. {sound_file}")
        
        for i, sound_file in enumerate(self.sound_files):
            if os.path.exists(sound_file):
                try:
                    sound = pygame.mixer.Sound(sound_file)
                    self.sounds.append(sound)
                    print(f"Loaded: {sound_file}")
                except pygame.error as e:
                    print(f"Error loading {sound_file}: {e}")
                    self.sounds.append(None)
            else:
                print(f"Warning: {sound_file} not found")
                self.sounds.append(None)
    
    def trigger_gpio_pulse(self, pin):
        """Send double-tap: two 1000ms HIGH pulses with 1000ms gap between them"""
        print(f"Triggering double-tap on GPIO {pin}: 2 x {self.pulse_duration * 1000}ms pulses with {self.pulse_duration * 1000}ms gap")
        
        # First pulse
        print(f"  First pulse: GPIO {pin} HIGH")
        GPIO.output(pin, GPIO.HIGH)
        time.sleep(self.pulse_duration)
        GPIO.output(pin, GPIO.LOW)
        print(f"  First pulse complete, GPIO {pin} LOW")
        
        # Gap between pulses
        print(f"  Waiting {self.pulse_duration * 1000}ms...")
        time.sleep(self.pulse_duration)
        
        # Second pulse
        print(f"  Second pulse: GPIO {pin} HIGH")
        GPIO.output(pin, GPIO.HIGH)
        time.sleep(self.pulse_duration)
        GPIO.output(pin, GPIO.LOW)
        print(f"  Second pulse complete, GPIO {pin} LOW")
        print(f"Double-tap sequence on GPIO {pin} completed")
    
    def play_sound(self, sound_index):
        """Play the specified sound file"""
        if sound_index < len(self.sounds) and self.sounds[sound_index]:
            print(f"Playing sound {sound_index + 1}: {self.sound_files[sound_index]}")
            self.sounds[sound_index].play()
        else:
            print(f"No sound available for sound {sound_index + 1}")
    
    def execute_action(self):
        """Execute the current timer action based on state"""
        current_time = datetime.now()
        
        if self.current_state == 0:
            # Fan ON
            print(f"[{current_time.strftime('%H:%M:%S')}] FAN ON")
            self.play_sound(0)  # Sound 1
            self.trigger_gpio_pulse(self.fan_on_pin)
            self.current_state = 1
            
        elif self.current_state == 1:
            # Fan OFF
            print(f"[{current_time.strftime('%H:%M:%S')}] FAN OFF")
            self.trigger_gpio_pulse(self.fan_off_pin)
            self.current_state = 2
            
        elif self.current_state == 2:
            # Snow ON
            print(f"[{current_time.strftime('%H:%M:%S')}] SNOW ON")
            self.play_sound(1)  # Sound 2
            self.trigger_gpio_pulse(self.snow_on_pin)
            self.current_state = 3
            
        elif self.current_state == 3:
            # Snow OFF
            print(f"[{current_time.strftime('%H:%M:%S')}] SNOW OFF")
            self.trigger_gpio_pulse(self.snow_off_pin)
            self.current_state = 0  # Reset cycle
        
        self.last_action_time = current_time
    
    def run(self):
        """Main timer loop"""
        print(f"Starting at {datetime.now().strftime('%H:%M:%S')}")
        
        # Execute first action immediately
        self.execute_action()
        
        try:
            while True:
                current_time = datetime.now()
                time_since_last = (current_time - self.last_action_time).total_seconds()
                
                if time_since_last >= self.cycle_duration:
                    self.execute_action()
                
                # Check every second
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up GPIO and pygame resources"""
        print("Cleaning up GPIO...")
        GPIO.cleanup()
        pygame.mixer.quit()
        print("Cleanup complete")

def main():
    """Main function to run the Fan and Snow controller"""
    print("=== MWBY2 Fan and Snow Controller ===")
    print("Timer-based Fan and Snow control with audio notifications")
    
    try:
        controller = SwitchController()
        controller.run()
    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure you're running on a Raspberry Pi")
        print("2. Run with sudo if you get permission errors: sudo python3 gpio_sound_player.py")
        print("3. Install required libraries: pip install RPi.GPIO pygame")
        print("4. Check GPIO connections and sound files")

if __name__ == "__main__":
    main()