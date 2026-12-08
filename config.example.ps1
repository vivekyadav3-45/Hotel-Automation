# Copy these lines into PowerShell. Never save your real key in a file.
$env:HOTEL_API_KEY = Read-Host "API key"
py main.py --live
