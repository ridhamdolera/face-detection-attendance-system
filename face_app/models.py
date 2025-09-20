# face_app/models.py
from django.db import models
from django.utils import timezone

class Student(models.Model):
    """Stores information about a single student."""

    # --- Choices for fields to create dropdowns in the admin panel ---
    COURSE_CHOICES = [
        ('BCA', 'BCA'),
        ('MCA', 'MCA'),
        ('BSc IT', 'BSc IT'),
        ('MSc IT', 'MSc IT'),
    ]
    SEMESTER_CHOICES = [
        ('I', 'I'), ('II', 'II'), ('III', 'III'),
        ('IV', 'IV'), ('V', 'V'), ('VI', 'VI'),
    ]

    # --- Model Fields ---
    name = models.CharField(max_length=100, help_text="Student's full name")
    roll_number = models.CharField(max_length=20, unique=True, help_text="Unique university roll number")
    department = models.CharField(max_length=100, default="Computer Science")
    course = models.CharField(max_length=50, choices=COURSE_CHOICES, default='BCA')
    semester = models.CharField(max_length=10, choices=SEMESTER_CHOICES, default='I')

    class Meta:
        verbose_name = "Student"
        verbose_name_plural = "Students"
        ordering = ['name'] # Order students by name alphabetically by default

    def __str__(self):
        return f"{self.name} ({self.roll_number})"

class Attendance(models.Model):
    """Stores a single attendance record for a student."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance_records")
    timestamp = models.DateTimeField(default=timezone.now)
    is_present = models.BooleanField(default=True, help_text="Indicates if the student was present")

    class Meta:
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"
        ordering = ['-timestamp'] # Show the most recent records first by default

    def __str__(self):
        local_time = timezone.localtime(self.timestamp)
        return f"{self.student.name} - Present on {local_time.strftime('%Y-%m-%d at %H:%M:%S')}"