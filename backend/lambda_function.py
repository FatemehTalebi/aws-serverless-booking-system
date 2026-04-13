"""
AWS Lambda function for handling booking requests.
Processes user input, validates data, prevents duplicate bookings,
and stores data in DynamoDB.
"""

import json
import uuid
import boto3
import re
from datetime import datetime
from boto3.dynamodb.conditions import Attr

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("TABLE_NAME")

EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body", "{}"))

        customer_name = body.get("customerName", "").strip()
        customer_email = body.get("customerEmail", "").strip()
        service_type = body.get("serviceType", "").strip()
        appointment_date = body.get("appointmentDate", "").strip()
        appointment_time = body.get("appointmentTime", "").strip()

        # Required fields
        if not all(
            [
                customer_name,
                customer_email,
                service_type,
                appointment_date,
                appointment_time,
            ]
        ):
            return response(400, {"message": "Missing required fields"})

        # Length validation
        if len(customer_name) > 50:
            return response(
                400, {"message": "Customer name must be 50 characters or less"}
            )

        if len(customer_email) > 100:
            return response(
                400, {"message": "Customer email must be 100 characters or less"}
            )

        if len(service_type) > 50:
            return response(
                400, {"message": "Service type must be 50 characters or less"}
            )

        if len(appointment_date) > 20 or len(appointment_time) > 20:
            return response(400, {"message": "Invalid date or time length"})

        # Email format validation
        if not re.match(EMAIL_REGEX, customer_email):
            return response(400, {"message": "Invalid email format"})

        # Date format validation
        try:
            datetime.strptime(appointment_date, "%Y-%m-%d")
        except ValueError:
            return response(
                400, {"message": "Invalid appointment date format. Use YYYY-MM-DD"}
            )

        # Time format validation
        try:
            datetime.strptime(appointment_time, "%H:%M")
        except ValueError:
            return response(
                400, {"message": "Invalid appointment time format. Use HH:MM"}
            )

        # Check for duplicate booking
        existing_booking = table.scan(
            FilterExpression=Attr("appointmentDate").eq(appointment_date)
            & Attr("appointmentTime").eq(appointment_time)
        )

        if existing_booking.get("Items"):
            return response(409, {"message": "This appointment slot is already booked"})

        booking_id = str(uuid.uuid4())
        created_at = datetime.utcnow().isoformat()

        item = {
            "bookingId": booking_id,
            "customerName": customer_name,
            "customerEmail": customer_email,
            "serviceType": service_type,
            "appointmentDate": appointment_date,
            "appointmentTime": appointment_time,
            "status": "Pending",
            "createdAt": created_at,
        }

        table.put_item(Item=item)

        return response(
            201, {"message": "Booking created successfully", "booking": item}
        )

    except Exception:
        return response(500, {"message": "Internal server error"})


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }
