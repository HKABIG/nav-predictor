import os

fromaddr = os.getenv("EMAIL_SENDER", "arcsejen@gmail.com")
toaddr = os.getenv("EMAIL_RECEIVER", "ajaygonepuri@gmail.com")
smtp_password = os.environ["EMAIL_PASSWORD"]