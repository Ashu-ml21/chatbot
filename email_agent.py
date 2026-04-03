import re
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

class EmailAgent:
    """Email Agent that uses an LLM to compose professional emails dynamically."""

    def __init__(self, smtp_server="smtp.gmail.com", smtp_port=587, llm_generate=None):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.llm_generate = llm_generate or self._fallback_generate

        raw_username = (
            os.getenv('SMTP_USERNAME') or
            os.getenv('EMAIL_USER') or ''
        )
        raw_password = (
            os.getenv('SMTP_PASSWORD') or
            os.getenv('EMAIL_PASSWORD') or ''
        )

        self.default_smtp_username = raw_username.strip().strip('"').strip("'")
        # Gmail App Passwords must have NO spaces
        self.default_smtp_password = raw_password.strip().strip('"').strip("'").replace(" ", "")

        if self.default_smtp_username:
            print(f"✅ Email credentials loaded for: {self.default_smtp_username}")
            print(f"✅ Password length (after cleaning): {len(self.default_smtp_password)} chars")
        else:
            print("⚠️  No email credentials found. Please check your .env file.")

    def _fallback_generate(self, prompt):
        return (
            "Subject: Message from AI Assistant\n\n"
            "I'm unable to generate a custom email at the moment. Please try again later."
        )

    def _extract_recipient_email(self, user_message):
        email_match = re.search(
            r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b',
            user_message
        )
        return email_match.group(0) if email_match else None

    def _generate_email_with_llm(self, user_message):
        prompt = f"""Based on the following request, write a complete, professional email.
The email must include a subject line starting with 'Subject:' on the first line,
followed by the body. Use a formal salutation, clear structure, and a closing signature.
Do not include any additional commentary.

Request: {user_message}

Email:"""
        generated = self.llm_generate(prompt).strip()
        lines = generated.split('\n', 1)
        subject = "Message from AI Assistant"
        body = generated

        if lines and lines[0].lower().startswith('subject:'):
            subject = lines[0][8:].strip()
            body = lines[1].strip() if len(lines) > 1 else ""

        return subject, body

    def _send_via_smtp(self, recipient, subject, body, username, password):
        """
        Core SMTP send function. Always strips spaces from password.
        Uses explicit ehlo() calls for reliability with Gmail.
        Returns (success: bool, message: str)
        """
        # Always clean password
        password = password.replace(" ", "").strip()

        if not username or not password:
            return False, "❌ SMTP credentials are missing or empty."

        if len(password) != 16:
            return False, (
                f"❌ Gmail App Password must be exactly 16 characters. "
                f"Yours is {len(password)} chars after removing spaces. "
                f"Please generate a fresh App Password at: "
                f"myaccount.google.com → Security → App passwords."
            )

        try:
            msg = MIMEMultipart()
            msg['From'] = username
            msg['To'] = recipient
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=30)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(username, password)
            server.sendmail(username, recipient, msg.as_string())
            server.quit()

            return True, (
                f"✅ **EMAIL SENT SUCCESSFULLY!**\n\n"
                f"📧 **To:** {recipient}\n"
                f"📋 **Subject:** {subject}\n\n"
                f"Your email has been delivered."
            )

        except smtplib.SMTPAuthenticationError:
            return False, (
                "❌ **Gmail Authentication Failed.**\n\n"
                "**Fix Steps:**\n"
                "1. Go to myaccount.google.com\n"
                "2. Security → 2-Step Verification → Make sure it's ON\n"
                "3. Security → App passwords → Select 'Mail' → Generate\n"
                "4. Copy the 16-char password into your .env as:\n"
                "   EMAIL_PASSWORD=\"abcd efgh ijkl mnop\"\n"
                "   (spaces are fine — the code removes them automatically)\n\n"
                "Note: Your normal Gmail password will NOT work here."
            )
        except smtplib.SMTPConnectError:
            return False, (
                f"❌ Cannot connect to {self.smtp_server}:{self.smtp_port}.\n"
                "Check your internet connection and firewall settings."
            )
        except smtplib.SMTPRecipientsRefused:
            return False, f"❌ Recipient address rejected by Gmail: {recipient}"
        except Exception as e:
            return False, f"❌ Unexpected error sending email: {str(e)}"

    def send_email_auto(self, user_message):
        """
        Automatically send an email based on the user's message.
        Extracts recipient from message, generates content via LLM, then sends.
        """
        recipient = self._extract_recipient_email(user_message)
        if not recipient:
            return (
                "❌ No recipient email address found in your message.\n"
                "Please include a valid email address (e.g. someone@gmail.com)."
            )

        try:
            subject, body = self._generate_email_with_llm(user_message)
        except Exception as e:
            return f"❌ Error generating email content: {e}"

        success, message = self._send_via_smtp(
            recipient, subject, body,
            self.default_smtp_username,
            self.default_smtp_password
        )
        return message

    def generate_email_preview(self, user_message):
        """Generate a preview without sending."""
        recipient = self._extract_recipient_email(user_message)
        if not recipient:
            return "❌ No recipient email address found. Please include an email address."

        try:
            subject, body = self._generate_email_with_llm(user_message)
        except Exception as e:
            return f"❌ Error generating preview: {e}"

        return (
            f"📧 **EMAIL PREVIEW**\n\n"
            f"**To:** {recipient}\n"
            f"**Subject:** {subject}\n\n"
            f"**Message:**\n{body}\n\n"
            f"---\n*Call send_email_auto() to send this email.*"
        )

    def send_email(self, recipient, subject, body, smtp_username=None, smtp_password=None):
        """
        Send an email with explicitly provided content and optional credential overrides.
        Returns (success: bool, message: str).
        """
        username = (smtp_username or self.default_smtp_username).strip()
        password = (smtp_password or self.default_smtp_password)
        return self._send_via_smtp(recipient, subject, body, username, password)