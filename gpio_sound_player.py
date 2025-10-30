#!/usr/bin/env python3
"""
ip address 192.168.10.141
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
        self.cycle_duration = 3 * 60  # 3 minutes in seconds (not used anymore)
        self.fan_on_duration = 5 * 60  # 5 minutes for fan ON
        self.snow_total_duration = 10 * 60  # 10 minutes total snow sequence
        self.break_duration = 2.5 * 60  # 2.5 minutes break between cycles
        self.pulse_duration = 1.0      # 1000ms pulse duration
        
        # Initialize pygame mixer for sound playback
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Setup GPIO
        self.setup_gpio()
        
        # Load sound files
        self.load_sounds()
        
        # Timer state
        # 0=Fan ON, 1=Break after Fan, 2=Snow sequence (10 min), 3=Break after Snow
        self.current_state = 0  
        self.last_action_time = datetime.now()
        self.fan_start_time = None  # Track when fan starts
        self.fan_sound_channel = None  # Track fan sound channel
        self.snow_start_time = None  # Track when snow sequence starts
        self.snow_sound_channel = None  # Track snow sound channel
        self.snow_machine_on = False  # Track if snow machine is currently on
        
        print("MWBY2 Fan and Snow Controller initialized!")
        print(f"Fan: ON=GPIO{self.fan_on_pin}, OFF=GPIO{self.fan_off_pin}")
        print(f"Snow: ON=GPIO{self.snow_on_pin}, OFF=GPIO{self.snow_off_pin}")
        print(f"Fan duration: {self.fan_on_duration/60} minutes")
        print(f"Snow sequence: {self.snow_total_duration/60} minutes total")
        print("Snow timing: 0:10-3:10 ON, 3:10-5:00 OFF, 5:00-7:30 ON, 7:30-10:00 OFF")
        print(f"Break duration: {self.break_duration/60} minutes")
        print("Cycle pattern: Fan (5min) → Break (2.5min) → Snow (10min) → Break (2.5min) → repeat")
        print("⚠️  CLOSED MONDAYS - System will be inactive on Mondays")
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
    
    def play_looping_sound(self, sound_index):
        """Play the specified sound file in a loop"""
        if sound_index < len(self.sounds) and self.sounds[sound_index]:
            print(f"Starting looped sound {sound_index + 1}: {self.sound_files[sound_index]}")
            # Play with -1 loops = infinite loop
            channel = self.sounds[sound_index].play(-1)
            return channel
        else:
            print(f"No sound available for sound {sound_index + 1}")
            return None
    
    def stop_looping_sound(self, channel):
        """Stop a looping sound"""
        if channel:
            channel.stop()
            print("Stopped looping sound")
    
    def is_business_open(self):
        """Check if business is open (closed on Mondays)"""
        current_day = datetime.now().weekday()  # Monday = 0, Sunday = 6
        if current_day == 0:  # Monday
            return False
        return True
    
    def handle_closed_day(self):
        """Handle operations when business is closed"""
        print(f"Business is CLOSED today (Monday). System will resume Tuesday.")
        print("All equipment will remain OFF during closed hours.")
        
        # Make sure everything is turned off
        if self.fan_sound_channel:
            self.stop_looping_sound(self.fan_sound_channel)
            self.fan_sound_channel = None
        if self.snow_sound_channel:
            self.stop_looping_sound(self.snow_sound_channel)
            self.snow_sound_channel = None
            
        # Ensure all GPIO is OFF
        GPIO.output(self.fan_on_pin, GPIO.LOW)
        GPIO.output(self.fan_off_pin, GPIO.LOW)
        GPIO.output(self.snow_on_pin, GPIO.LOW)
        GPIO.output(self.snow_off_pin, GPIO.LOW)
        
        # Reset state for when we reopen
        self.current_state = 0
        self.fan_start_time = None
        self.snow_start_time = None
        self.snow_machine_on = False
    
    def execute_action(self):
        """Execute the current timer action based on state"""
        current_time = datetime.now()
        
        # Check if business is open before any operations
        if not self.is_business_open():
            self.handle_closed_day()
            return
        
        if self.current_state == 0:
            # Fan ON - start looping sound and turn on fan
            print(f"[{current_time.strftime('%H:%M:%S')}] FAN ON for 5 minutes")
            self.fan_sound_channel = self.play_looping_sound(0)  # Start looping sound
            self.trigger_gpio_pulse(self.fan_on_pin)
            self.fan_start_time = current_time
            self.current_state = 1
            print(f"Fan will run until {(current_time + timedelta(seconds=self.fan_on_duration)).strftime('%H:%M:%S')}")
            
        elif self.current_state == 1:
            # Check if fan has been running for 5 minutes
            if self.fan_start_time and (current_time - self.fan_start_time).total_seconds() >= self.fan_on_duration:
                # Fan OFF after 5 minutes - start break period
                print(f"[{current_time.strftime('%H:%M:%S')}] FAN OFF - Starting 2.5 minute break")
                self.stop_looping_sound(self.fan_sound_channel)
                self.trigger_gpio_pulse(self.fan_off_pin)
                self.fan_start_time = None
                self.fan_sound_channel = None
                self.current_state = 1.5  # Break after fan
                print(f"Break ends at {(current_time + timedelta(seconds=self.break_duration)).strftime('%H:%M:%S')} - then Snow will start")
            else:
                # Still waiting for 5 minutes to pass
                if self.fan_start_time:
                    remaining_time = self.fan_on_duration - (current_time - self.fan_start_time).total_seconds()
                    print(f"Fan still running... {remaining_time:.0f} seconds remaining")
                return  # Don't update last_action_time, keep checking
            
        elif self.current_state == 1.5:
            # Break after Fan - silent period
            time_since_break = (current_time - self.last_action_time).total_seconds()
            if time_since_break >= self.break_duration:
                print(f"[{current_time.strftime('%H:%M:%S')}] Break complete - Starting Snow sequence")
                self.current_state = 2
                return  # Immediately proceed to snow
            else:
                remaining_break = self.break_duration - time_since_break
                print(f"Break in progress... {remaining_break:.0f} seconds until Snow starts")
                return  # Stay in break, don't update last_action_time
            
        elif self.current_state == 2:
            # Snow sequence - 10 minute total with complex timing
            if not self.snow_start_time:
                # Start of snow sequence
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW SEQUENCE START - 10 minutes total")
                print("Playing snow sound for 10 seconds before first snow activation...")
                self.snow_sound_channel = self.play_looping_sound(1)  # Start looping snow sound
                self.snow_start_time = current_time
                self.snow_machine_on = False
                print(f"Snow sequence will end at {(current_time + timedelta(seconds=self.snow_total_duration)).strftime('%H:%M:%S')}")
                return
            
            # Calculate elapsed time in snow sequence
            elapsed_time = (current_time - self.snow_start_time).total_seconds()
            
            # Check if snow sequence is complete (10 minutes)
            if elapsed_time >= self.snow_total_duration:
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW SEQUENCE COMPLETE - 10 minutes finished")
                self.stop_looping_sound(self.snow_sound_channel)
                if self.snow_machine_on:
                    print("Turning off snow machine at end of sequence")
                    self.trigger_gpio_pulse(self.snow_off_pin)
                    self.snow_machine_on = False
                self.snow_start_time = None
                self.snow_sound_channel = None
                self.current_state = 3  # Go to break after snow
                print(f"Starting 2.5 minute break - ends at {(current_time + timedelta(seconds=self.break_duration)).strftime('%H:%M:%S')}")
                return
            
            # Snow machine timing logic
            if elapsed_time >= 10 and elapsed_time < 12 and not self.snow_machine_on:
                # Turn ON at 10 seconds
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW MACHINE ON (first period)")
                self.trigger_gpio_pulse(self.snow_on_pin)
                self.snow_machine_on = True
                
            elif elapsed_time >= 190 and elapsed_time < 192 and self.snow_machine_on:
                # Turn OFF at 3:10 (190 seconds)
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW MACHINE OFF (end of first period)")
                self.trigger_gpio_pulse(self.snow_off_pin)
                self.snow_machine_on = False
                
            elif elapsed_time >= 300 and elapsed_time < 302 and not self.snow_machine_on:
                # Turn ON at 5:00 (300 seconds)
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW MACHINE ON (second period)")
                self.trigger_gpio_pulse(self.snow_on_pin)
                self.snow_machine_on = True
                
            elif elapsed_time >= 450 and elapsed_time < 452 and self.snow_machine_on:
                # Turn OFF at 7:30 (450 seconds)
                print(f"[{current_time.strftime('%H:%M:%S')}] SNOW MACHINE OFF (end of second period)")
                self.trigger_gpio_pulse(self.snow_off_pin)
                self.snow_machine_on = False
            
            # Show progress every 30 seconds
            if int(elapsed_time) % 30 == 0:
                remaining_time = self.snow_total_duration - elapsed_time
                snow_status = "ON" if self.snow_machine_on else "OFF"
                print(f"Snow sequence: {elapsed_time/60:.1f}/10.0 min elapsed, machine {snow_status}, {remaining_time/60:.1f} min remaining")
            
            return  # Stay in snow sequence, don't update last_action_time
            
        elif self.current_state == 3:
            # Break after Snow - silent period
            time_since_break = (current_time - self.last_action_time).total_seconds()
            if time_since_break >= self.break_duration:
                print(f"[{current_time.strftime('%H:%M:%S')}] Break complete - Starting Fan sequence")
                self.current_state = 0  # Back to fan
                return  # Immediately proceed to fan
            else:
                remaining_break = self.break_duration - time_since_break
                print(f"Break in progress... {remaining_break:.0f} seconds until Fan starts")
                return  # Stay in break, don't update last_action_time
        
        self.last_action_time = current_time
    
    def run(self):
        """Main timer loop"""
        print(f"Starting at {datetime.now().strftime('%H:%M:%S')}")
        
        # Execute first action immediately
        self.execute_action()
        
        try:
            while True:
                current_time = datetime.now()
                
                # Check if business is open
                if not self.is_business_open():
                    # It's Monday - business is closed
                    self.handle_closed_day()
                    # Check every hour instead of every second on closed days
                    print(f"[{current_time.strftime('%H:%M:%S')}] Sleeping for 1 hour (closed day)")
                    time.sleep(3600)  # Sleep for 1 hour
                    continue
                
                # Business is open - normal operations
                # Check different states every second
                if self.current_state == 1 and self.fan_start_time:
                    # Fan is running - check if 5 minutes are up
                    self.execute_action()
                elif self.current_state == 2 and self.snow_start_time:
                    # Snow sequence is running - check timing for machine on/off
                    self.execute_action()
                elif self.current_state == 1.5 or self.current_state == 3:
                    # In break periods - check if break time is up
                    self.execute_action()
                elif self.current_state == 0 or self.current_state == 2:
                    # Ready to start fan or snow - execute immediately
                    self.execute_action()
                
                # Check every second during open days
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