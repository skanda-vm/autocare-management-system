import csv
import json
import os
from datetime import datetime, timedelta
from collections import Counter

VEHICLE_FILE = "vehicles.csv"
SERVICE_FILE = "services.json"
BILL_FILE = "billing.csv"
DATE_FORMAT = "%d-%m-%Y"
SERVICE_INTERVAL = 180  # days (our assumption)

vehicles = {}
services = []


def load_data():
    """Load vehicle and service records from files."""
    global services

    if os.path.exists(VEHICLE_FILE):
        with open(VEHICLE_FILE, "r", newline="") as f:
            vehicles.clear()
            for row in csv.DictReader(f):
                vid = row.pop("vehicle_id")
                vehicles[vid] = row

    if os.path.exists(SERVICE_FILE):
        with open(SERVICE_FILE, "r") as f:
            try:
                services = json.load(f)
            except json.JSONDecodeError:
                # Stop here so a later save cannot overwrite the damaged file
                raise SystemExit(SERVICE_FILE + " is damaged. Fix or move it, then restart.")


def save_vehicles():
    with open(VEHICLE_FILE, "w", newline="") as f:
        fields = ["vehicle_id", "registration", "model", "brand", "owner"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows({"vehicle_id": vid, **v} for vid, v in vehicles.items())


def save_services():
    """Save services and keep the billing file in step with them."""
    with open(SERVICE_FILE, "w") as f:
        json.dump(services, f, indent=4)
    save_bills()


def save_bills():
    fields = ["service_id", "vehicle_id", "date", "service_type", "cost"]
    with open(BILL_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(s for s in services if s["status"] == "Completed")


def valid_date(date_text):
    try:
        return datetime.strptime(date_text, DATE_FORMAT).date()
    except ValueError:
        return None


def read_cost():
    """Return a non-negative cost, or None if the input is invalid."""
    try:
        cost = float(input("Enter service cost (Rs.): "))
    except ValueError:
        return None
    return cost if 0 <= cost < float("inf") else None


def find_service(sid):
    return next((s for s in services if s["service_id"] == sid), None)


def registration_taken(registration, own_id=None):
    return any(v["registration"].lower() == registration.lower() and vid != own_id
               for vid, v in vehicles.items())


# ---------------- A. VEHICLE MANAGEMENT ----------------

def add_vehicle():
    vid = input("Enter Vehicle ID: ").strip()
    if not vid or vid in vehicles:
        print("Invalid or already-used Vehicle ID.")
        return

    registration = input("Enter Registration Number: ").strip()
    if registration_taken(registration):
        print("This registration number is already registered.")
        return

    model = input("Enter Model: ").strip()
    brand = input("Enter Brand: ").strip()
    owner = input("Enter Owner Name: ").strip()

    if not all([registration, model, brand, owner]):
        print("All fields are required.")
        return

    vehicles[vid] = {
        "registration": registration,
        "model": model,
        "brand": brand,
        "owner": owner
    }
    save_vehicles()
    print("Vehicle added successfully.")


def display_vehicles():
    if not vehicles:
        print("No vehicles registered.")
        return

    print("\n--- REGISTERED VEHICLES ---")
    for vid, v in vehicles.items():
        print(f"{vid} | {v['registration']} | {v['model']} | "
              f"{v['brand']} | Owner: {v['owner']}")


def search_vehicle():
    key = input("Enter Vehicle ID or Registration Number: ").strip().lower()
    found = False
    for vid, v in vehicles.items():
        if key == vid.lower() or key == v["registration"].lower():
            print(vid, v)
            found = True
    if not found:
        print("Vehicle not found.")


def update_vehicle():
    vid = input("Enter Vehicle ID to update: ").strip()
    if vid not in vehicles:
        print("Vehicle not found.")
        return

    v = vehicles[vid]
    print("Press Enter to keep the existing value.")
    for field, label in [
        ("registration", "Registration Number"),
        ("model", "Model"),
        ("brand", "Brand"),
        ("owner", "Owner Name")
    ]:
        new_value = input(f"{label} [{v[field]}]: ").strip()
        if not new_value:
            continue
        if field == "registration" and registration_taken(new_value, vid):
            print("Registration number belongs to another vehicle; not changed.")
            continue
        v[field] = new_value

    save_vehicles()
    print("Vehicle details updated.")


def delete_vehicle():
    vid = input("Enter Vehicle ID to delete: ").strip()
    if vid not in vehicles:
        print("Vehicle not found.")
        return

    if any(s["vehicle_id"] == vid for s in services):
        print("Cannot delete: service records exist for this vehicle.")
        return

    del vehicles[vid]
    save_vehicles()
    print("Vehicle deleted.")


def owner_wise_vehicles():
    owner = input("Enter Owner Name: ").strip().lower()
    found = False
    for vid, v in vehicles.items():
        if v["owner"].lower() == owner:
            print(vid, v)
            found = True
    if not found:
        print("No vehicles found for this owner.")


# ---------------- B. SERVICE MANAGEMENT ----------------

def add_service():
    sid = input("Enter Service ID: ").strip()
    if not sid or find_service(sid):
        print("Service ID is blank or already exists.")
        return

    vid = input("Enter Vehicle ID: ").strip()
    if vid not in vehicles:
        print("Vehicle is not registered.")
        return

    service_type = input("Enter Service Type: ").strip()
    date_text = input("Enter Service Date (DD-MM-YYYY): ").strip()
    date_value = valid_date(date_text)

    if not date_value or date_value > datetime.today().date() or not service_type:
        print("Enter a service type and a valid date that is not in the future.")
        return

    cost = read_cost()
    if cost is None:
        print("Enter a valid non-negative cost.")
        return

    services.append({
        "service_id": sid,
        "vehicle_id": vid,
        "service_type": service_type,
        "date": date_text,
        "appointment_time": "",
        "cost": cost,
        "status": "Completed"
    })
    save_services()
    print("Service record added and billing record saved.")


def schedule_appointment():
    sid = input("Enter Appointment/Service ID: ").strip()
    if not sid or find_service(sid):
        print("Service ID is blank or already exists.")
        return

    vid = input("Enter Vehicle ID: ").strip()
    if vid not in vehicles:
        print("Vehicle is not registered.")
        return

    service_type = input("Enter Service Type: ").strip()
    date_text = input("Enter Appointment Date (DD-MM-YYYY): ").strip()
    appointment_date = valid_date(date_text)
    time_text = input("Enter Appointment Time (e.g. 10:30 AM): ").strip()

    if not appointment_date or appointment_date < datetime.today().date():
        print("Enter a valid date that is today or in the future.")
        return
    if not service_type or not time_text:
        print("Service type and time are required.")
        return

    services.append({
        "service_id": sid,
        "vehicle_id": vid,
        "service_type": service_type,
        "date": date_text,
        "appointment_time": time_text,
        "cost": 0.0,
        "status": "Scheduled"
    })
    save_services()
    print("Appointment scheduled successfully.")


def update_service_status():
    s = find_service(input("Enter Service ID: ").strip())
    if not s:
        print("Service ID not found.")
        return

    print("1. Scheduled\n2. Completed\n3. Cancelled")
    choice = input("Select new status: ").strip()
    status = {"1": "Scheduled", "2": "Completed", "3": "Cancelled"}.get(choice)
    if not status:
        print("Invalid choice.")
        return

    cost = 0.0
    if status == "Completed":
        if valid_date(s["date"]) > datetime.today().date():
            print("A future appointment cannot be marked Completed.")
            return
        cost = read_cost()
        if cost is None:
            print("Invalid cost.")
            return

    s["status"], s["cost"] = status, cost
    save_services()
    print("Service status updated.")


def display_service_history():
    vid = input("Enter Vehicle ID: ").strip()
    if vid not in vehicles:
        print("Vehicle not found.")
        return

    found = False
    print(f"\nService history for {vehicles[vid]['registration']}:")
    for s in services:
        if s["vehicle_id"] == vid:
            found = True
            print(f"ID: {s['service_id']} | Type: {s['service_type']} | "
                  f"Date: {s['date']} | Time: {s['appointment_time'] or '-'} | "
                  f"Cost: Rs.{s['cost']:.2f} | Status: {s['status']}")
    if not found:
        print("No service history available.")


def maintenance_cost():
    vid = input("Enter Vehicle ID: ").strip()
    if vid not in vehicles:
        print("Vehicle not found.")
        return

    total = sum(s["cost"] for s in services
                if s["vehicle_id"] == vid and s["status"] == "Completed")
    print(f"Total maintenance cost for {vid}: Rs. {total:.2f}")


def vehicles_due_for_service():
    today = datetime.today().date()
    last_service = {}
    for s in services:
        if s["status"] == "Completed":
            date_value = valid_date(s["date"])
            vid = s["vehicle_id"]
            if date_value:
                last_service[vid] = max(date_value, last_service.get(vid, date_value))

    found = False
    print("\n--- VEHICLES DUE FOR NEXT SERVICE ---")
    for vid, last_date in last_service.items():
        due_date = last_date + timedelta(days=SERVICE_INTERVAL)
        if vid in vehicles and due_date <= today:
            found = True
            v = vehicles[vid]
            print(f"{vid} | {v['registration']} | {v['model']} | Due date: {due_date}")
    if not found:
        print("No vehicles are currently due for service.")
    print(f"Note: Next service interval is assumed to be {SERVICE_INTERVAL} days.")


# ---------------- C. SERVICE ANALYTICS ----------------

def service_analytics():
    completed = [s for s in services if s["status"] == "Completed"]

    print("\n--- SERVICE ANALYTICS ---")

    model_counts = Counter()
    brand_counts = Counter()
    owner_counts = Counter()
    type_counts = Counter()

    for s in completed:
        vid = s["vehicle_id"]
        if vid in vehicles:
            model_counts[vehicles[vid]["model"].upper()] += 1
            brand_counts[vehicles[vid]["brand"].upper()] += 1
            owner_counts[vehicles[vid]["owner"].upper()] += 1
        type_counts[s["service_type"].upper()] += 1

    print("\n1. Top 3 frequently serviced models:")
    if model_counts:
        for model, count in model_counts.most_common(3):
            print(model, "-", count, "services")
    else:
        print("No completed services.")

    revenue = sum(s["cost"] for s in completed)
    print(f"\n2. Total service revenue: Rs. {revenue:.2f}")

    print("\n3. Most popular service type:")
    if type_counts:
        print(type_counts.most_common(1)[0][0])
    else:
        print("No service data.")

    average = revenue / len(completed) if completed else 0
    print(f"\n4. Average service cost: Rs. {average:.2f}")

    print("\n5. Brand-wise service statistics:")
    if brand_counts:
        for brand, count in brand_counts.items():
            print(brand, "-", count, "services")
    else:
        print("No service data.")

    print("\n6. Customers with highest service frequency:")
    if owner_counts:
        highest = max(owner_counts.values())
        for owner, count in owner_counts.items():
            if count == highest:
                print(owner, "-", count, "services")
    else:
        print("No service data.")


# ---------------- D. REPORTS AND DATA MANAGEMENT ----------------

def monthly_report():
    month = input("Enter month and year (MM-YYYY): ").strip()
    try:
        datetime.strptime(month, "%m-%Y")
    except ValueError:
        print("Invalid format. Use MM-YYYY.")
        return

    selected = []
    for s in services:
        date_value = valid_date(s["date"])
        if (date_value and date_value.strftime("%m-%Y") == month
                and s["status"] == "Completed"):
            selected.append(s)

    revenue = sum(s["cost"] for s in selected)
    filename = "monthly_report_" + month.replace("-", "_") + ".txt"

    with open(filename, "w") as f:
        f.write("AUTOCARE MONTHLY SERVICE AND REVENUE REPORT\n")
        f.write("Month: " + month + "\n")
        f.write("Completed services: " + str(len(selected)) + "\n")
        f.write(f"Total revenue: Rs. {revenue:.2f}\n\n")
        for s in selected:
            v = vehicles.get(s["vehicle_id"], {})
            f.write(
                f"{s['service_id']} | {s['vehicle_id']} | "
                f"{v.get('registration', 'Unknown')} | "
                f"{s['service_type']} | {s['date']} | "
                f"Rs. {s['cost']:.2f}\n"
            )

    print("Monthly report generated:", filename)
    print("Completed services:", len(selected))
    print(f"Total revenue: Rs. {revenue:.2f}")


def reports_menu():
    while True:
        print("\n--- REPORTS AND DATA MANAGEMENT ---")
        print("1. Save vehicle details in CSV")
        print("2. Save service records in JSON")
        print("3. Maintain billing records (CSV)")
        print("4. Load previous records")
        print("5. Generate monthly service and revenue report")
        print("6. Back to main menu")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            save_vehicles()
            print("Vehicle details saved to", VEHICLE_FILE)
        elif choice == "2":
            save_services()
            print("Service records saved to", SERVICE_FILE)
        elif choice == "3":
            print("Billing records are maintained in", BILL_FILE)
            print("The file is updated automatically whenever services are saved.")
        elif choice == "4":
            load_data()
            print("Previous records loaded.")
        elif choice == "5":
            monthly_report()
        elif choice == "6":
            break
        else:
            print("Invalid choice.")


# ---------------- MAIN PROGRAM ----------------

def main():
    load_data()
    actions = {
        "1": add_vehicle,
        "2": display_vehicles,
        "3": search_vehicle,
        "4": update_vehicle,
        "5": delete_vehicle,
        "6": owner_wise_vehicles,
        "7": add_service,
        "8": schedule_appointment,
        "9": update_service_status,
        "10": display_service_history,
        "11": maintenance_cost,
        "12": vehicles_due_for_service,
        "13": service_analytics,
        "14": reports_menu,
    }

    while True:
        print("\n======================================")
        print("       AUTOCARE MANAGEMENT SYSTEM")
        print("======================================")
        print("A. VEHICLE MANAGEMENT")
        print("1. Add vehicle")
        print("2. Display all vehicles")
        print("3. Search vehicle")
        print("4. Update vehicle")
        print("5. Delete vehicle")
        print("6. Display owner-wise vehicles")
        print("\nB. SERVICE MANAGEMENT")
        print("7. Add service record")
        print("8. Schedule service appointment")
        print("9. Update service status")
        print("10. Display service history")
        print("11. Calculate maintenance cost per vehicle")
        print("12. Identify vehicles due for next service")
        print("\nC. SERVICE ANALYTICS")
        print("13. Display all service analytics")
        print("\nD. REPORTS AND DATA MANAGEMENT")
        print("14. Reports and data management")
        print("15. Save all data and exit")

        choice = input("\nEnter your choice: ").strip()

        if choice in actions:
            actions[choice]()
        elif choice == "15":
            save_vehicles()
            save_services()
            print("All data saved. Thank you for using AutoCare!")
            break
        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()
