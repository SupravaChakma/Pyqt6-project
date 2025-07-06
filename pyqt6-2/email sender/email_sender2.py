import smtplib, ssl
def send_email(recipient, email):
    port = 465
    smtp_server = "smtp.gmail.com"
    sender = "supravachakma356@gmail.com"
    password = "zdpf ytxn wcyh gznc"
    
    context = ssl.create_default_context()

    with smtplib.SMTP_SSL(smtp_server, port, context=context) as smtp:
        smtp.login(sender,password)
        smtp.sendmail(sender, recipient,email)