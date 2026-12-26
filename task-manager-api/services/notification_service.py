"""Notificações por e-mail. Configuração injetada (sem credenciais no código) e sem estado global.

Observação: este serviço não é chamado por nenhuma rota (igual ao projeto original). Ele foi
mantido, limpo e configurável por ambiente, para ser plugado em task_service quando necessário.
"""
import logging
import smtplib

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host, port, user, password):
        self.host = host
        self.port = port
        self.user = user
        self.password = password

    @classmethod
    def from_config(cls, config):
        return cls(config['SMTP_HOST'], config['SMTP_PORT'], config['SMTP_USER'], config['SMTP_PASSWORD'])

    @property
    def enabled(self):
        return bool(self.host and self.user and self.password)

    def send_email(self, to, subject, body):
        if not self.enabled:
            logger.warning('SMTP não configurado; e-mail para %s não enviado', to)
            return False
        try:
            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.user, self.password)
                server.sendmail(self.user, to, f'Subject: {subject}\n\n{body}')
            logger.info('Email enviado para %s', to)
            return True
        except (smtplib.SMTPException, OSError) as err:
            logger.error('Erro ao enviar email: %s', err)
            return False

    def notify_task_assigned(self, user, task):
        subject = f'Nova task atribuída: {task.title}'
        body = (
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você."
            f'\n\nPrioridade: {task.priority}\nStatus: {task.status}'
        )
        return self.send_email(user.email, subject, body)

    def notify_task_overdue(self, user, task):
        subject = f'Task atrasada: {task.title}'
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        return self.send_email(user.email, subject, body)
