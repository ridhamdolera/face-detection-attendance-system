# face_app/views.py

# --- Django Imports ---
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.files.base import ContentFile
from django.db.models import Count
from django.db.models.functions import TruncDay

# --- Standard Library Imports ---
import json
import base64
import io
import os
from datetime import date, datetime, timedelta
from django.utils import timezone

# --- Third-party Library Imports ---
import cv2
import numpy as np
from PIL import Image

# --- Local Imports ---
from .models import Student, Attendance


# =============================================================================
# SETUP AND HELPER FUNCTIONS
# =============================================================================

# --- Load Pre-trained Models and Recognizer ---
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
TRAINER_PATH = os.path.join(settings.BASE_DIR, 'media', 'trainer', 'trainer.yml')

faceCascade = cv2.CascadeClassifier(CASCADE_PATH)
recognizer = cv2.face.LBPHFaceRecognizer_create()

# --- Robust Model Loading ---
# Try to load the trained model, but don't crash if it doesn't exist yet.
try:
    recognizer.read(TRAINER_PATH)
    print("[INFO] Pre-trained model loaded successfully.")
except cv2.error:
    print("[WARNING] Could not load pre-trained model. Please register a student to create one.")

def train_model():
    """
    Reads all images from the dataset, trains the LBPH recognizer,
    and saves the trained model file.
    """
    dataset_path = os.path.join(settings.MEDIA_ROOT, 'dataset')
    
    if not os.path.exists(dataset_path) or not os.listdir(dataset_path):
        print("[INFO] Dataset is empty. Skipping training.")
        return

    def getImagesAndLabels(path):
        imagePaths = [os.path.join(path, f) for f in os.listdir(path)]
        faceSamples, ids = [], []
        for imagePath in imagePaths:
            try:
                PIL_img = Image.open(imagePath).convert('L')
                img_numpy = np.array(PIL_img, 'uint8')
                student_id = int(os.path.split(imagePath)[-1].split(".")[1])
                faces = faceCascade.detectMultiScale(img_numpy)
                for (x, y, w, h) in faces:
                    faceSamples.append(img_numpy[y:y+h, x:x+w])
                    ids.append(student_id)
            except Exception as e:
                print(f"[WARNING] Could not process image {imagePath}: {e}")
        return faceSamples, ids

    print("[INFO] Training faces...")
    faces, ids = getImagesAndLabels(dataset_path)
    
    if not faces:
        print("[WARNING] No faces found in dataset. Training aborted.")
        return
        
    recognizer.train(faces, np.array(ids))
    
    trainer_dir = os.path.dirname(TRAINER_PATH)
    os.makedirs(trainer_dir, exist_ok=True)
    recognizer.write(TRAINER_PATH)
    print(f"[INFO] {len(np.unique(ids))} faces trained. Model saved to {TRAINER_PATH}")

# =============================================================================
# PAGE RENDERING VIEWS (GET REQUESTS)
# =============================================================================

# face_app/views.py



def home(request):
    """
    Renders the main page and passes the current day's attendance status.
    """
    total_students = Student.objects.all()
    today = date.today()
    
    # Get attendance records for today
    attendance_today = Attendance.objects.filter(timestamp__date=today)
    
    # Get a list of students who are already present
    present_students_today = [att.student for att in attendance_today]
    
    # Calculate counts
    present_count = len(present_students_today)
    absent_count = total_students.count() - present_count
    
    context = {
        'students': total_students,
        'total_student_count': total_students.count(),
        'present_count': present_count,
        'absent_count': absent_count,
        'present_students_today': present_students_today,
    }
    return render(request, 'face_app/home.html', context)


def register_view(request):
    """Renders the registration page and lists existing students."""
    students = Student.objects.all().order_by('-id')
    return render(request, 'face_app/register.html', {'students': students})

def about_view(request):
    """Renders the about page."""
    return render(request, 'face_app/about.html')

def contact_view(request):
    """Renders the contact page."""
    return render(request, 'face_app/contact.html')

# =============================================================================
# API VIEWS (FOR JAVASCRIPT/AJAX CALLS)
# =============================================================================

@csrf_exempt
def process_frame(request):
    """Receives a video frame, recognizes faces, and marks attendance."""
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method'})
    
    try:
        data = json.loads(request.body)
        image_data = data.get('image').split(',')[1]
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        frame = np.array(image)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = faceCascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(30, 30))

        for (x, y, w, h) in faces:
            student_id, confidence = recognizer.predict(gray[y:y+h, x:x+w])

            if confidence < 60:  # Confidence threshold
                try:
                    student = Student.objects.get(pk=student_id)
                    today = date.today()
                    if not Attendance.objects.filter(student=student, timestamp__date=today).exists():
                        Attendance.objects.create(student=student)
                        return JsonResponse({'status': 'success', 'name': student.name, 'student_id': student.id})
                    else:
                        return JsonResponse({'status': 'already_marked', 'name': student.name, 'student_id': student.id})
                except Student.DoesNotExist:
                    return JsonResponse({'status': 'no_match', 'name': 'Unknown ID'})
            else:
                return JsonResponse({'status': 'no_match', 'name': 'Unknown'})
        
        return JsonResponse({'status': 'no_face_detected'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@csrf_exempt
def register_student(request):
    """Handles new student registration, saves face samples, and triggers model training."""
    if request.method == 'POST':
        data = json.loads(request.body)
        
        student = Student.objects.create(
            name=data['name'],
            roll_number=data['roll_number'],
            department=data['department'],
            course=data['course'],
            semester=data['semester']
        )
        
        dataset_dir = os.path.join(settings.MEDIA_ROOT, 'dataset')
        os.makedirs(dataset_dir, exist_ok=True)

        for i, sample_data in enumerate(data['face_samples']):
            format, imgstr = sample_data.split(';base64,')
            image_file = ContentFile(base64.b64decode(imgstr), name=f"User.{student.id}.{i+1}.jpg")
            file_path = os.path.join(dataset_dir, image_file.name)
            with open(file_path, 'wb+') as f:
                f.write(image_file.read())
        
        train_model() # Automatically retrain the model

        response_data = {
            'id': student.id, 'name': student.name, 'roll_number': student.roll_number,
            'course': student.course, 'semester': student.semester,
        }
        return JsonResponse({
            'status': 'success',
            'message': f'Student {student.name} registered!',
            'student': response_data
        })
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})

@csrf_exempt
def contact_submit(request):
    """Handles the contact form submission."""
    if request.method == 'POST':
        data = json.loads(request.body)
        print(f"Contact form submission: {data}") # Placeholder for sending email
        return JsonResponse({'status': 'success', 'message': 'Your message was sent!'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})



# This view renders the report page and populates the course filter
def report_view(request):
    courses = Student.objects.values_list('course', flat=True).distinct().order_by('course')
    context = {
        'courses': courses
    }
    return render(request, 'face_app/report.html', context)

# This is the complete, working API view for generating report data
def generate_report_api(request):
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    course = request.GET.get('course')

    try:
        # --- Data Filtering ---
        start_date = timezone.make_aware(datetime.strptime(start_date_str, '%Y-%m-%d'))
        end_date = timezone.make_aware(datetime.strptime(end_date_str, '%Y-%m-%d')) + timedelta(days=1)

        students_queryset = Student.objects.all()
        if course:
            students_queryset = students_queryset.filter(course=course)
        
        # All attendance records within the date range for the selected students
        attendance_queryset = Attendance.objects.filter(
            timestamp__range=(start_date, end_date),
            student__in=students_queryset
        )

        # --- Aggregation and Calculation ---
        total_students = students_queryset.count()
        
        # Group attendance by day and count unique students present each day
        daily_summary = attendance_queryset.annotate(day=TruncDay('timestamp')) \
            .values('day') \
            .annotate(present_count=Count('student', distinct=True)) \
            .order_by('day')

        # --- Prepare Data for Frontend ---
        
        # For Stats Cards
        total_days = daily_summary.count()
        total_present_marks = attendance_queryset.count()
        total_possible_marks = total_students * total_days
        total_actual_marks = sum(item['present_count'] for item in daily_summary)
        avg_attendance = round((total_actual_marks / total_possible_marks) * 100, 1) if total_possible_marks > 0 else 0

        # For Line Chart (Attendance Trends)
        trend_labels = [item['day'].strftime('%b %d') for item in daily_summary]
        trend_data = [item['present_count'] for item in daily_summary]
        
        # For Doughnut Chart (Distribution)
        total_absent_marks = total_possible_marks - total_actual_marks

        # For Detailed Table
        table_data = []
        for item in daily_summary:
            absent_count = total_students - item['present_count']
            percentage = round((item['present_count'] / total_students) * 100, 1) if total_students > 0 else 0
            table_data.append({
                'date': item['day'].strftime('%Y-%m-%d'),
                'total_students': total_students,
                'present': item['present_count'],
                'absent': absent_count,
                'percentage': percentage,
                'status': 'Good' if percentage >= 75 else 'Low'
            })
            
        # Final JSON data structure
        data = {
            'stats': {
                'total_students': total_students,
                'avg_attendance': avg_attendance,
                'total_days': total_days,
                'total_sessions': total_present_marks,
            },
            'trend_chart': { 'labels': trend_labels, 'data': trend_data, },
            'distribution_chart': {
                'present': total_actual_marks,
                'absent': total_absent_marks if total_absent_marks >= 0 else 0,
            },
            'table_data': table_data,
        }
        return JsonResponse(data)

    except Exception as e:
        print(f"Error generating report: {e}")
        return JsonResponse({'error': 'An error occurred'}, status=500)
    
