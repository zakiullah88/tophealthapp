import dateparser

MONITORING_TYPES = {
    "rpm", "rtm", "ccm",
    "remote patient monitoring",
    "remote therapeutic monitoring",
    "chronic care management"
}

# Mapping abbreviations and full names to full names
MONTH_MAP = {
    "jan": "January", "january": "January",
    "feb": "February", "february": "February",
    "mar": "March", "march": "March",
    "apr": "April", "april": "April",
    "may": "May",
    "jun": "June", "june": "June",
    "jul": "July", "july": "July",
    "aug": "August", "august": "August",
    "sep": "September", "sept": "September", "september": "September",
    "oct": "October", "october": "October",
    "nov": "November", "november": "November",
    "dec": "December", "december": "December"
}

def validate_input(value: str, rule: str | None) -> str | None:
    value_clean = value.lower().strip()
    
    if rule == "date":
        dt = dateparser.parse(value, settings={"PREFER_DATES_FROM": "future"})
        if not dt:
            return "Invalid date. Please enter a valid date (e.g., '2 June', 'tomorrow')."
        return dt.date().isoformat()
    
    elif rule == "time":
        dt = dateparser.parse(value)
        if not dt:
            return "Invalid time. Please enter a valid time (e.g., '14:30')."
        return dt.time().strftime("%H:%M")
    
    elif rule == "monitoring_type":
        if value_clean not in MONITORING_TYPES:
            return "Invalid monitoring type. Please choose RPM, RTM, or CCM only."
        return value.upper()
    
    elif rule == "integer":
        if not value.isdigit():
            return "Invalid number. Please enter digits only."
        return value
    
    elif rule == "month":
        if value_clean not in MONTH_MAP:
            return "Invalid month. Please enter a valid month name (e.g., 'January', 'Feb')."
        return MONTH_MAP[value_clean]
    
    return value