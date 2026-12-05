PARCELX | Courier Parcel Dispatch & Consignment Tracker
MCA III Semester Python Programming Lab | 25PG00038

RUN: Extract the entire ZIP. Double-click Run_ParcelX.bat or run python app.py.
Requires Python 3 with Tkinter (standard Windows Python installer includes it).
No pip packages required. The included SQLite database contains fictional demo records.
Select a parcel to view history and populate the edit form. Clear form before booking.
Enter sender/receiver details, six-digit PIN, weight (0 < kg <= 100), and service.
Book Parcel creates a unique tracking number and initial history entry.
Save edits changes selected parcel details; Delete removes it and its history after confirmation.
Select a parcel, choose status, enter location and click Update Status.
Hub management supports add, edit and delete. Hub records are independent reference data.
Search by tracking number, sender, receiver or destination. Export CSV exports matching rows.
Pricing is a demonstration assumption: Rs 50 + Rs 40/kg Standard or Rs 80/kg Express.
Tracking is manually entered, not GPS or connected to a real courier.
Run python -m unittest -v for automated database tests.
Screenshots were captured from the running application on Linux; Windows appearance may differ.
Review and understand the code before presenting; university requires independent development.
