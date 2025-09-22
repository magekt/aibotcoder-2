import sys
import time
import threading
import queue
from typing import Dict, Optional, Callable, List
from enum import Enum
from datetime import datetime

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    WHITE = '\033[97m'

class UserAction(Enum):
    """User interaction actions"""
    APPROVE = 'approve'
    REJECT = 'reject'
    SKIP = 'skip'
    QUIT = 'quit'

class InteractiveController:
    """Controls user interaction and progress display"""
    
    def __init__(self):
        self.last_progress_length = 0
        self.start_time = datetime.now()
        self.paused = False
        self.stopped = False
        self.command_queue = queue.Queue()
        self.current_phase = None
        self._setup_keyboard_listener()
    
    def _setup_keyboard_listener(self):
        """Setup keyboard command listener thread"""
        def listener():
            while not self.stopped:
                if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
                    line = sys.stdin.readline().strip().lower()
                    if line:
                        self.handle_command(line)
                time.sleep(0.1)
        
        self.listener_thread = threading.Thread(target=listener, daemon=True)
        self.listener_thread.start()
    
    def show_controls(self):
        """Display available controls"""
        print("\n" + "="*60)
        print(f"{Colors.CYAN}Available Controls:{Colors.ENDC}")
        print(f"  {Colors.WHITE}p{Colors.ENDC} - Pause/Resume")
        print(f"  {Colors.WHITE}s{Colors.ENDC} - Skip current phase")
        print(f"  {Colors.WHITE}a{Colors.ENDC} - Approve current changes")
        print(f"  {Colors.WHITE}r{Colors.ENDC} - Reject current changes")
        print(f"  {Colors.WHITE}q{Colors.ENDC} - Stop gracefully")
        print(f"  {Colors.WHITE}h{Colors.ENDC} - Show this help")
        print("="*60 + "\n")
    
    def handle_command(self, command: str) -> Optional[UserAction]:
        """Handle user keyboard commands"""
        if command == 'p':
            self.paused = not self.paused
            state = "PAUSED" if self.paused else "RESUMED"
            print(f"\n{Colors.WARNING}⏯️  Process {state}{Colors.ENDC}")
            return UserAction.PAUSE if self.paused else UserAction.CONTINUE
            
        elif command == 's':
            print(f"\n{Colors.WARNING}⏭️  Skipping current phase{Colors.ENDC}")
            return UserAction.SKIP
            
        elif command == 'a':
            print(f"\n{Colors.OKGREEN}✅ Changes approved{Colors.ENDC}")
            return UserAction.APPROVE
            
        elif command == 'r':
            print(f"\n{Colors.FAIL}❌ Changes rejected{Colors.ENDC}")
            return UserAction.REJECT
            
        elif command == 'q':
            print(f"\n{Colors.WARNING}🛑 Stopping gracefully...{Colors.ENDC}")
            self.stopped = True
            return UserAction.STOP
            
        elif command == 'h':
            self.show_controls()
            return None
            
        return None
    
    def update_progress(self, phase: str, progress: float, status: str = ""):
        """Update progress bar with proper clearing"""
        width = 50
        filled = int(width * progress)
        bar = '=' * filled + ' ' * (width - filled)
        
        # Create progress line
        progress_line = f"\r{Colors.CYAN}{phase}{Colors.ENDC} [{bar}] {progress*100:.1f}%"
        if status:
            progress_line += f" | {status}"
        
        # Clear previous line
        if self.last_progress_length:
            sys.stdout.write('\r' + ' ' * self.last_progress_length + '\r')
        
        # Write new progress
        sys.stdout.write(progress_line)
        sys.stdout.flush()
        
        # Store length for next update
        self.last_progress_length = len(progress_line)
    
    def wait_while_paused(self):
        """Wait while process is paused"""
        while self.paused and not self.stopped:
            time.sleep(0.1)
    
    def confirm_changes(self, changes: List[Dict]) -> bool:
        """Get user confirmation for changes"""
        print("\n\n📋 Changes to be made:")
        for i, change in enumerate(changes, 1):
            print(f"\n{i}. {change['type']} in {change['file']}")
            if 'original' in change:
                print(f"   From: {change['original']}")
                print(f"   To:   {change['replacement']}")
        
        while True:
            response = input("\nApply these changes? (y/n): ").lower()
            if response in ('y', 'yes'):
                return True
            if response in ('n', 'no'):
                return False
                
    def cleanup(self):
        """Clean up display"""
        if self.last_progress_length:
            sys.stdout.write('\r' + ' ' * self.last_progress_length + '\r')
            sys.stdout.flush()

class ProgressSpinner:
    """Animated progress spinner"""
    def __init__(self, message: str = ""):
        self.message = message
        self.spinner_chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        self.current = 0
        self.active = False
    
    def __enter__(self):
        self.active = True
        self.thread = threading.Thread(target=self._spin)
        self.thread.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.active = False
        self.thread.join()
        sys.stdout.write('\r' + ' ' * (len(self.message) + 2) + '\r')
    
    def _spin(self):
        while self.active:
            sys.stdout.write(f"\r{self.spinner_chars[self.current]} {self.message}")
            sys.stdout.flush()
            self.current = (self.current + 1) % len(self.spinner_chars)
            time.sleep(0.1)

def print_progress_summary(phase: str, changes: int, duration: float):
    """Print phase completion summary"""
    print(f"\n{Colors.OKGREEN}✅ {phase} complete:{Colors.ENDC}")
    print(f"   📝 {changes} changes made")
    print(f"   ⏱️  Duration: {duration:.1f}s")
    print(f"   ⏱️  Duration: {duration:.1f}s")
