"""
Author: Mackenzie Hodgson
Assignment: #2
Description: Port Scanner — A tool that scans a target machine for open network ports
"""

# TODO: Import the required modules (Step ii)
import socket
import threading
import sqlite3
import os
import platform
import datetime

# TODO: Print Python version and OS name (Step iii)
print("Python Version:", platform.python_version())
print("Operating System:", os.name)

# TODO: Create the common_ports dictionary (Step iv)
# Dictionary mapping common port numbers to their service names
common_ports = {
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    443: "HTTPS",
    3306: "MySQL",
    3389: "RDP",
    8080: "HTTP-Alt"
}

# TODO: Create the NetworkTool parent class (Step v)
class NetworkTool:
    def __init__(self, target):
        self.__target = target

    # Q3: What is the benefit of using @property and @target.setter?
    # Using @property and @target.setter allows us to control access to the
    # private __target attribute without exposing it directly. The setter lets
    # us validate the value before storing it, so we can reject empty strings
    # or other invalid inputs. This is safer than letting code set self.__target
    # directly, because it keeps validation logic in one place.

    @property
    def target(self):
        return self.__target

    @target.setter
    def target(self, value):
        if value == "":
            print("Error: Target cannot be empty")
        else:
            self.__target = value

    def __del__(self):
        print("NetworkTool instance destroyed")

# Q1: How does PortScanner reuse code from NetworkTool?
# PortScanner inherits from NetworkTool using class PortScanner(NetworkTool),
# which means it automatically gets the target property, getter, setter, and
# destructor from the parent class without rewriting them. For example,
# PortScanner calls super().__init__(target) in its constructor to store the
# target IP using NetworkTool's private __target attribute and validation logic.

# TODO: Create the PortScanner child class that inherits from NetworkTool (Step vi)
class PortScanner(NetworkTool):
    # - Constructor: call super().__init__(target), initialize self.scan_results = [], self.lock = threading.Lock()
    def __init__(self, target):
        super().__init__(target)
        self.scan_results = []
        self.lock = threading.Lock()

    # - Destructor: print "PortScanner instance destroyed", call super().__del__()
    def __del__(self):
        print("PortScanner instance destroyed")
        super().__del__()

    # - scan_port(self, port):
    def scan_port(self, port):
        # Q4: What would happen without try-except here?
        # Without try-except, if the target machine is unreachable or the
        # socket times out, Python would raise an unhandled exception and the
        # entire program would crash immediately. This would stop all threads
        # and no scan results would be saved. The try-except block lets us
        # catch socket errors gracefully, print a helpful message, and continue
        # scanning the remaining ports without crashing.

        # - try-except with socket operations
        try:
            # - Create socket, set timeout, connect_ex
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((self.target, port))
            # - Determine Open/Closed status
            if result == 0:
                status = "Open"
            else:
                status = "Closed"
            # - Look up service name from common_ports (use "Unknown" if not found)
            service_name = common_ports.get(port, "Unknown")
            # - Acquire lock, append (port, status, service_name) tuple, release lock
            self.lock.acquire()
            self.scan_results.append((port, status, service_name))
            self.lock.release()
        except socket.error as e:
            print(f"Error scanning port {port}: {e}")
        finally:
            # - Close socket in finally block
            sock.close()

    # - get_open_ports(self): Use list comprehension to return only "Open" results
    def get_open_ports(self):
        return [result for result in self.scan_results if result[1] == "Open"]

    # Q2: Why do we use threading instead of scanning one port at a time?
    # Threading allows multiple ports to be scanned simultaneously rather than
    # waiting for each one to time out before moving to the next. Without
    # threading, scanning 1024 ports with a 1-second timeout each would take
    # over 17 minutes in the worst case. With threads, all ports are scanned
    def scan_range(self, start_port, end_port):
        pass


# TODO: Create save_results(target, results) function (Step vii)
def save_results(target, results):
    # - Connect to scan_history.db
    try:
        conn = sqlite3.connect("scan_history.db")
        cursor = conn.cursor()
        # - CREATE TABLE IF NOT EXISTS scans (id, target, port, status, service, scan_date)
        cursor.execute("""CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target TEXT,
            port INTEGER,
            status TEXT,
            service TEXT,
            scan_date TEXT
        )""")
        # - INSERT each result with datetime.datetime.now()
        for result in results:
            port, status, service = result
            cursor.execute(
                "INSERT INTO scans (target, port, status, service, scan_date) VALUES (?, ?, ?, ?, ?)",
                (target, port, status, service, str(datetime.datetime.now()))
            )
        # - Commit and close
        conn.commit()
        conn.close()
    # - Wrap in try-except for sqlite3.Error
    except sqlite3.Error as e:
        print(f"Database error: {e}")


# TODO: Create load_past_scans() function (Step viii)
def load_past_scans():
    # - Connect to scan_history.db
    try:
        conn = sqlite3.connect("scan_history.db")
        cursor = conn.cursor()
        # - SELECT all from scans
        cursor.execute("SELECT * FROM scans")
        rows = cursor.fetchall()
        # - Print each row in readable format
        for row in rows:
            scan_id, target, port, status, service, scan_date = row
            print(f"[{scan_date}] {target} : Port {port} ({service}) - {status}")
        # - Close connection
        conn.close()
    # - Handle missing table/db: print "No past scans found."
    except sqlite3.Error:
        print("No past scans found.")


# ============================================================
# MAIN PROGRAM
# ============================================================
if __name__ == "__main__":

    # TODO: Get user input with try-except (Step ix)
    # - Target IP (default "127.0.0.1" if empty)
    try:
        target_input = input("Enter target IP address (press Enter for 127.0.0.1): ").strip()
        if target_input == "":
            target_input = "127.0.0.1"
    except ValueError:
        print("Invalid input. Please enter a valid integer.")
        target_input = "127.0.0.1"

    # - Start port (1-1024)
    while True:
        try:
            start_port = int(input("Enter starting port number (1-1024): "))
            if start_port < 1 or start_port > 1024:
                print("Port must be between 1 and 1024.")
                continue
            break
        except ValueError:
            print("Invalid input. Please enter a valid integer.")

    # - End port (1-1024, >= start port)
    while True:
        try:
            end_port = int(input("Enter ending port number (1-1024): "))
            if end_port < 1 or end_port > 1024:
                print("Port must be between 1 and 1024.")
                continue
            if end_port < start_port:
                print("End port must be greater than or equal to start port.")
                continue
            break
        except ValueError:
            print("Invalid input. Please enter a valid integer.")

    # TODO: After valid input (Step x)
    # - Create PortScanner object
    scanner = PortScanner(target_input)
    # - Print scanning message
    print(f"Scanning {target_input} from port {start_port} to {end_port}...")
    # - Call scan_range()
    scanner.scan_range(start_port, end_port)

    # - Call get_open_ports() and print results
    open_ports = scanner.get_open_ports()
    print(f"\n--- Scan Results for {target_input} ---")
    for port, status, service in open_ports:
        print(f"Port {port}: Open ({service})")
    print("------")
    # - Print total open ports found
    print(f"Total open ports found: {len(open_ports)}")

    # - Call save_results()
    save_results(target_input, scanner.scan_results)

    # - Ask about past scan history
    history_choice = input("\nWould you like to see past scan history? (yes/no): ").strip().lower()
    if history_choice == "yes":
        load_past_scans()


# Q5: New Feature Proposal
# I would add a port risk classifier that categorizes each open port as HIGH,
# MEDIUM, or LOW risk based on its known security exposure. It would use a
# nested if-statement to check if the port is in a high-risk list (like 21, 22,
# 23, 3389) first, then a medium-risk list (like 25, 110, 143, 3306), and
# otherwise label it LOW risk, giving the user a quick security summary.
# Diagram: See diagram_101597352.png in the repository root