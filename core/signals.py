from django.db.models.signals import (
    post_save, post_delete, pre_save)
from django.dispatch import receiver
from django.utils import timezone
from .models import Task, Project, TaskEvent




def update_project_task_count(project):
    count = Task.objects.filter(
        project=project).count()
    

    print("update_project_task_count: ", count)
    Project.objects.filter(
        pk=project.pk
    ).update(task_count=count)

@receiver(post_save, sender=Task)
def task_post_save(
        sender, instance, created, **kwargs):
    # instance = the saved Task
    # created = True if new record
    project = instance.project
    
    update_project_task_count(project)


@receiver(pre_save, sender=Task)
def log_task_changes(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old = Task.objects.get(pk=instance.pk)
    except Task.DoesNotExist:
        return

    if old.status != instance.status:
        TaskEvent.objects.create(
            task=instance,
            event_type='status_changed',
            description=f"Status changed from '{old.get_status_display()}' to '{instance.get_status_display()}'"
        )
    if old.priority != instance.priority:
        TaskEvent.objects.create(
            task=instance,
            event_type='priority_changed',
            description=f"Priority changed from '{old.get_priority_display()}' to '{instance.get_priority_display()}'"
        )
    if old.assigned_to != instance.assigned_to:
        old_user = old.assigned_to.username if old.assigned_to else 'nobody'
        new_user = instance.assigned_to.username if instance.assigned_to else 'nobody'
        TaskEvent.objects.create(
            task=instance,
            event_type='assigned',
            description=f"Assigned changed from '{old_user}' to '{new_user}'"
        )
    if old.deadline != instance.deadline:
        TaskEvent.objects.create(
            task=instance,
            event_type='deadline_changed',
            description=f"Deadline changed from '{old.deadline}' to '{instance.deadline}'"
        )



# core/signals.py
from django.core.mail import send_mail
from django.conf import settings

@receiver(post_save, sender=Task)
def task_post_save(sender, instance,
                   created, **kwargs):
    print("email task create datrigerda")
    # ... existing code ...
    if created:
        print("email task create sheikmna")
        owner_email = \
            instance.project.owner.email
        print("email task create sheikmna",owner_email)
        if owner_email:
            print("email task create gaigzavna",owner_email)
            send_mail(
                subject=f'[TeamFlow] New task'
                  f' in "{instance.project.name}"',
                message=f'New: {instance.title}',
                from_email=settings
                  .DEFAULT_FROM_EMAIL,
                recipient_list=[owner_email],
                fail_silently=False,
            )
