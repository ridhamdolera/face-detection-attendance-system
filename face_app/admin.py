# face_app/admin.py
from django.contrib import admin
from .models import Student, Attendance

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Student model.
    """
    # Display all the important fields in the list view
    list_display = ('id', 'name', 'roll_number', 'department', 'course', 'semester')
    
    # Allow searching by name, roll number, and department
    search_fields = ('name', 'roll_number', 'department')
    
    # Provide filters for department, course, and semester
    list_filter = ('department', 'course', 'semester')
    
    # Make some fields editable directly in the list view for convenience
    list_editable = ('department', 'course', 'semester')
    
    list_per_page = 20

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Attendance model.
    """
    # Display student name and custom-formatted date and time
    list_display = ('student', 'get_date', 'get_time', 'is_present')
    
    # Allow filtering by timestamp and fields from the related Student model
    list_filter = ('timestamp', 'student__department', 'student__course', 'student__semester')
    
    # Allow searching by the related student's name and roll number
    search_fields = ('student__name', 'student__roll_number')
    
    # Adds a date-based drilldown navigation
    date_hierarchy = 'timestamp'

    # Custom method to get a clean date string from the timestamp
    def get_date(self, obj):
        return obj.timestamp.strftime('%Y-%m-%d')
    get_date.short_description = 'Date' # Sets the column header
    get_date.admin_order_field = 'timestamp' # Allows sorting by this column

    # Custom method to get a clean time string from the timestamp
    def get_time(self, obj):
        return obj.timestamp.strftime('%H:%M:%S')
    get_time.short_description = 'Time' # Sets the column header