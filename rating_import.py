import json
import os

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.course.models import Course, Review
from apps.user.models import CustomUser


class Command(BaseCommand):
    help = 'Import all courses rating from JSON file (optimized)'

    def handle(self, *args, **options):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, 'new/all-ratings.json')

        # ---------- READ FILE ----------
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)

            if not isinstance(json_data, list):
                self.stdout.write(self.style.ERROR('JSON root must be a list'))
                return

            total_courses = len(json_data)
            self.stdout.write(self.style.SUCCESS(f'Total ratings found: {total_courses}'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Failed to read JSON file: {e}"))
            return

        count_created = 0
        count_skipped = 0
        count_error = 0

        # ---------- PROCESS DATA ----------
        with transaction.atomic():
            for rating_data in json_data:
                try:
                    comment = str(rating_data.get('comment', '')).strip()
                    rating_raw = rating_data.get('rating', 0)
                    user_old_id = str(rating_data.get('user_id', '')).strip()
                    course_old_id = str(rating_data.get('course_id', '')).strip()

                    # Convert rating safely
                    try:
                        rating = int(float(rating_raw))
                    except Exception:
                        rating = 0

                    course = Course.objects.filter(old_id=course_old_id).first()
                    user = CustomUser.objects.filter(old_id=user_old_id).first()

                    if not course:
                        self.stdout.write(
                            self.style.WARNING(f"Course not found (old_id={course_old_id})")
                        )
                        count_error += 1
                        continue

                    if not user:
                        self.stdout.write(
                            self.style.WARNING(f"User not found (old_id={user_old_id})")
                        )
                        count_error += 1
                        continue

                    # Avoid duplicate review (same course + user)
                    exists = Review.objects.filter(
                        course=course,
                        user=user
                    ).exists()

                    if exists:
                        count_skipped += 1
                        continue

                    Review.objects.create(
                        course=course,
                        user=user,
                        rating=rating,
                        comment=comment,
                        is_approved=True
                    )

                    count_created += 1

                except Exception as e:
                    count_error += 1
                    self.stdout.write(
                        self.style.ERROR(f"Error processing record: {e}")
                    )

        # ---------- SUMMARY ----------
        self.stdout.write(self.style.SUCCESS("------ IMPORT SUMMARY ------"))
        self.stdout.write(self.style.SUCCESS(f"Created: {count_created}"))
        self.stdout.write(self.style.WARNING(f"Skipped (duplicate): {count_skipped}"))
        self.stdout.write(self.style.ERROR(f"Errors: {count_error}"))
        self.stdout.write(self.style.SUCCESS("Import completed successfully ✅"))
