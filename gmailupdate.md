Yes, it's technically possible. The app already sends appointment emails, and it can use a real mail server such as Gmail instead of the local Mailpit test inbox. I haven't changed anything yet.

How to set it up

In your Google account, turn on 2-Step Verification, then create an App Password (Google Account → Security → App passwords). Use that 16-character password, not your normal Gmail password.

In .env, uncomment and fill these lines:

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your.address@gmail.com
SMTP_PASSWORD=your-16-character-app-password
SMTP_FROM=your.address@gmail.com


Make sure patient 1's email address in the database is the Gmail address you want to test with. Appointment emails go to the address stored on the patient's account.
Restart the app with docker compose up -d --build --wait, then book, reschedule or cancel an appointment for patient 1 to trigger an email.

Before you do this with someone else's Gmail

Only use an inbox you control or one whose owner has agreed. The project's README says it's for synthetic data and not for real patients. An email about a medical appointment arriving in a real person's inbox could confuse or worry them, even though the record is synthetic.
For testing, use your own Gmail. Set patient 1's email to your address, so you can check the emails without involving anyone else.
Keep the app password out of Git. .env is already in .gitignore, so don't copy it into the README or any other tracked file.
Remember that emails show times in UTC, as the README notes, so a test appointment may look a few hours off from your local time.

If you want, I can add a short "Sending real emails" section to the README with these steps and the warnings above.