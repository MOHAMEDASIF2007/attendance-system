import smtplib
import threading
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from utils.helpers import load_settings

class NotificationService:
    @staticmethod
    def _send_email_thread(to_email, subject, body_html):
        settings = load_settings()
        if not settings.get("enable_email", False):
            logging.info("Email notifications are disabled in settings.")
            return

        smtp_server = settings.get("smtp_server")
        smtp_port = settings.get("smtp_port")
        sender_email = settings.get("sender_email")
        sender_password = settings.get("sender_password")

        if not sender_email or not sender_password:
            logging.error("SMTP Credentials are empty. Cannot send email.")
            return

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"Smart Attendance System <{sender_email}>"
            msg["To"] = to_email

            part_html = MIMEText(body_html, "html")
            msg.attach(part_html)

            # Connect to SMTP server
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.ehlo()
            server.starttls()  # Secure connection
            server.ehlo()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, to_email, msg.as_string())
            server.quit()
            logging.info(f"Notification email sent successfully to {to_email}")
        except Exception as e:
            logging.error(f"Failed to send email to {to_email}: {e}")

    @classmethod
    def send_attendance_notification(cls, details):
        """
        details: dict containing student_id, name, date, time, status, email
        """
        to_email = details.get("email")
        if not to_email:
            logging.warning("No email address provided for student. Skipping notification.")
            return

        student_name = details.get("name")
        status = details.get("status")
        date_str = details.get("date")
        time_str = details.get("time")

        subject = f"Attendance Marked: {status} ({date_str})"
        
        status_color = "#16A34A" if status == "Present" else "#D97706"
        
        body_html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #F9FAFB; padding: 20px; color: #1F2937;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                    <div style="background-color: #1E3A8A; padding: 20px; text-align: center; color: #FFFFFF;">
                        <h2 style="margin: 0; font-size: 20px;">Smart Attendance System</h2>
                    </div>
                    <div style="padding: 24px; line-height: 1.6;">
                        <p style="margin-top: 0; font-size: 16px;">Hello <strong>{student_name}</strong>,</p>
                        <p>Your attendance has been successfully recorded automatically by the facial recognition system.</p>
                        
                        <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                            <tr>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB; font-weight: bold;">Status:</td>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB; color: {status_color}; font-weight: bold; font-size: 16px;">{status}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB; font-weight: bold;">Date:</td>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB;">{date_str}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB; font-weight: bold;">Time Logged:</td>
                                <td style="padding: 8px 0; border-bottom: 1px solid #E5E7EB;">{time_str}</td>
                            </tr>
                        </table>
                        
                        <p style="color: #6B7280; font-size: 13px; margin-bottom: 0;">This is an automated notification from your institution's B.Tech IT Attendance Monitoring Platform. Please do not reply directly to this message.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        # Run SMTP dispatch in a background thread to prevent UI freezing
        t = threading.Thread(target=cls._send_email_thread, args=(to_email, subject, body_html))
        t.daemon = True
        t.start()

    @classmethod
    def send_absentee_notification(cls, student_name, student_email, date_str):
        if not student_email:
            return

        subject = f"Attendance Alert: Absent on {date_str}"
        body_html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #F9FAFB; padding: 20px; color: #1F2937;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                    <div style="background-color: #EF4444; padding: 20px; text-align: center; color: #FFFFFF;">
                        <h2 style="margin: 0; font-size: 20px;">Smart Attendance System - Absentee Warning</h2>
                    </div>
                    <div style="padding: 24px; line-height: 1.6;">
                        <p style="margin-top: 0; font-size: 16px;">Hello <strong>{student_name}</strong>,</p>
                        <p>We noticed that you were not registered by our automated facial recognition monitors today (<strong>{date_str}</strong>).</p>
                        
                        <div style="background-color: #FEF2F2; border-left: 4px solid #EF4444; padding: 12px; color: #991B1B; margin: 20px 0; border-radius: 4px;">
                            <strong>Your status has been logged as: Absent</strong>
                        </div>
                        
                        <p>If you believe this is an error, please verify with your class advisor or department head immediately.</p>
                        
                        <p style="color: #6B7280; font-size: 13px; margin-bottom: 0;">This is an automated notification. Please contact your administrator for changes.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        t = threading.Thread(target=cls._send_email_thread, args=(student_email, subject, body_html))
        t.daemon = True
        t.start()
