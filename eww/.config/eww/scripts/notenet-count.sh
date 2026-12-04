#!/bin/sh
# Open tasks of the project selected in notenet, for the bar button (defpoll).
# Asks the local service (~/notenet, 127.0.0.1:8737) for /api/summary:
#   {"project": "...", "title": "Work", "open": 5, "total": 9}
# Prints the number, or an empty line when it is 0 or the service is not running.
open="$(curl -s --max-time 1 http://127.0.0.1:8737/api/summary 2> /dev/null | jq -r '.open // empty' 2> /dev/null)"
if [ -n "$open" ] && [ "$open" != "0" ]; then
    echo "$open"
else
    echo ""
fi
