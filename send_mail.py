import smtplib 
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from __init__ import fromaddr, toaddr, smtp_password   

# def send_mail(fromaddr=fromaddr, toaddr=toaddr):
#     msg = MIMEMultipart()
#     msg['From'] = fromaddr
#     msg['To'] = toaddr
#     msg['Subject'] = "Test Mail"

#     body = "This is a test mail from python"
#     msg.attach(MIMEText(body, 'plain'))

#     filename = "holdings_data.json"
#     attachment = open(filename, "rb")

#     part = MIMEBase('application', 'octet-stream')
#     part.set_payload(attachment.read())
#     encoders.encode_base64(part)
#     part.add_header('Content-Disposition', f"attachment; filename= {filename}")

#     msg.attach(part)

#     smtp_server = "smtp.gmail.com"
#     smtp_port = 587
#     smtp_username = fromaddr
#     smtp_password = os.getenv("EMAIL_PASSWORD")  

#     try:
#         server = smtplib.SMTP(smtp_server, smtp_port)
#         server.starttls()
#         server.login(smtp_username, smtp_password)
#         server.sendmail(fromaddr, toaddr, msg.as_string())
#         server.quit()
#         print("Email sent successfully.")
#     except Exception as e:
#         print(f"Error sending email: {e}")

def send_mail(message="not file the analysis messages"):
    msg = MIMEMultipart()
    msg['From'] = fromaddr
    msg['To'] = toaddr
    msg['Subject'] = "Analysis Report"

    body = message
    msg.attach(MIMEText(body, 'plain'))

    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    smtp_username = fromaddr

    filename1 = "price_changes.json"
    attachment1 = open(filename1, "rb")

    part1 = MIMEBase('application', 'octet-stream')
    part1.set_payload(attachment1.read())
    encoders.encode_base64(part1)
    part1.add_header('Content-Disposition', f"attachment; filename= {filename1}")

    msg.attach(part1)

    filename2 = "nav_calculation.json"
    attachment2 = open(filename2, "rb")

    part2 = MIMEBase('application', 'octet-stream')
    part2.set_payload(attachment2.read())
    encoders.encode_base64(part2)
    part2.add_header('Content-Disposition', f"attachment; filename= {filename2}")

    msg.attach(part2)

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(fromaddr, toaddr, msg.as_string())
        server.quit()
        print("Email sent successfully.")
    except Exception as e:
        print(f"Error sending email: {e}")

if __name__ == "__main__":
    send_mail()