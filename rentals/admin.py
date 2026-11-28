from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Category, Location, Car, Booking, CustomerProfile, VehicleInspection, MaintenanceRecord
from .widgets import DragDropImageWidget


class CarAdminForm(forms.ModelForm):
    """Car admin form wired with drag-and-drop image upload widget."""
    class Meta:
        model = Car
        fields = '__all__'
        widgets = {
            'image': DragDropImageWidget(),
        }

    def clean(self):
        cleaned_data = super().clean()
        image = cleaned_data.get('image')
        # If no image was received via request.FILES (e.g. browser drag/drop DataTransfer restriction),
        # retrieve the base64 backup submitted via image_b64
        if not image:
            b64_data = self.data.get('image_b64', '').strip()
            if b64_data and ';base64,' in b64_data:
                import base64
                import uuid
                from django.core.files.base import ContentFile
                try:
                    format_part, imgstr = b64_data.split(';base64,', 1)
                    ext = 'jpg'
                    if 'image/' in format_part:
                        sub = format_part.split('image/')[-1].split(';')[0]
                        if sub in ('png', 'jpeg', 'jpg', 'webp', 'gif'):
                            ext = 'jpg' if sub == 'jpeg' else sub
                    filename = f"car_{uuid.uuid4().hex[:10]}.{ext}"
                    cleaned_data['image'] = ContentFile(base64.b64decode(imgstr), name=filename)
                except Exception:
                    pass
        return cleaned_data

admin.site.site_header = "RideKari Car Hire Admin"
admin.site.site_title = "RideKari Portal"
admin.site.index_title = "Fleet & Reservation Management"


class CustomerProfileInline(admin.StackedInline):
    model = CustomerProfile
    can_delete = False
    verbose_name_plural = 'Customer Profile'


# Re-register UserAdmin to include CustomerProfile
User = get_user_model()
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = (CustomerProfileInline,)


class VehicleInspectionInline(admin.TabularInline):
    model = VehicleInspection
    extra = 0
    fields = ('inspection_type', 'odometer_reading', 'fuel_level', 'exterior_condition', 'interior_condition', 'has_all_documents', 'created_at')
    readonly_fields = ('created_at',)


class MaintenanceRecordInline(admin.TabularInline):
    model = MaintenanceRecord
    extra = 0
    fields = ('service_type', 'status', 'service_date', 'next_service_due_date', 'next_service_due_km', 'cost', 'service_provider')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'cars_count')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)

    def cars_count(self, obj):
        return obj.cars.count()
    cars_count.short_description = "Total Cars"


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'address', 'phone', 'is_active')
    list_filter = ('city', 'is_active')
    search_fields = ('name', 'city', 'address')


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    form = CarAdminForm
    list_display = (
        'thumbnail',
        'display_name',
        'year',
        'category',
        'license_plate',
        'mileage_formatted',
        'daily_rate',
        'transmission',
        'service_status_badge',
        'is_featured',
        'is_active',
        'row_actions',
    )
    list_filter = ('category', 'transmission', 'fuel_type', 'is_featured', 'is_active', 'year')
    search_fields = ('brand', 'model_name', 'license_plate')
    list_editable = ('daily_rate', 'is_featured', 'is_active')
    inlines = [MaintenanceRecordInline]
    readonly_fields = ('image_preview',)

    fieldsets = (
        ('🚗 Vehicle Identity', {
            'fields': (
                ('brand', 'model_name', 'year'),
                ('license_plate', 'category'),
            )
        }),
        ('💰 Pricing & Status', {
            'fields': (
                ('daily_rate',),
                ('is_active', 'is_featured'),
            )
        }),
        ('⚙️ Specifications', {
            'fields': (
                ('transmission', 'fuel_type'),
                ('seats', 'doors', 'luggage_capacity'),
                ('has_air_conditioning', 'has_gps', 'has_bluetooth'),
                ('mileage',),
            )
        }),
        ('🖼️ Vehicle Images', {
            'description': 'Drag & drop a photo, click to browse, or paste (Ctrl+V). Then optionally paste a web image URL.',
            'fields': (
                'image',
                'image_url',
            )
        }),
        ('📝 Description', {
            'fields': ('description',),
            'classes': ('collapse',),
        }),
    )

    def image_preview(self, obj):
        url = obj.photo_url
        return format_html(
            '<div style="margin: 8px 0;">'
            '<img src="{}" style="max-width: 480px; max-height: 280px; object-fit: cover; '
            'border-radius: 12px; border: 2px solid #e2e8f0; box-shadow: 0 4px 6px rgba(0,0,0,0.1);" />'
            '<p style="font-size: 11px; color: #64748b; margin-top: 6px;">📸 Current vehicle image — '
            'upload a new file below or change the URL to update it.</p>'
            '</div>',
            url
        )
    image_preview.short_description = "Current Image Preview"

    def thumbnail(self, obj):
        url = obj.photo_url
        return format_html(
            '<div style="width: 54px; height: 38px; border-radius: 8px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.15); box-shadow: 0 2px 8px rgba(0,0,0,0.3); background: #0b1120; display: flex; align-items: center; justify-content: center;">'
            '  <img src="{}" style="width: 100%; height: 100%; object-fit: cover;" loading="lazy" />'
            '</div>',
            url
        )
    thumbnail.short_description = "Vehicle"

    def mileage_formatted(self, obj):
        return f"{obj.mileage:,} km"
    mileage_formatted.short_description = "Odometer"

    def service_status_badge(self, obj):
        if obj.overdue_maintenance:
            return format_html(
                '<span class="rk-status-badge" style="background: rgba(239, 68, 68, 0.18); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">⚠️ Service Due</span>'
            )
        return format_html(
            '<span class="rk-status-badge" style="background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">✓ Fleet Ready</span>'
        )
    service_status_badge.short_description = "Health"

    def row_actions(self, obj):
        change_url = reverse('admin:rentals_car_change', args=[obj.pk])
        delete_url = reverse('admin:rentals_car_delete', args=[obj.pk])
        return format_html(
            '<div class="rk-row-actions">'
            '  <a href="{}" class="rk-btn rk-btn-edit" title="Edit Vehicle">✏️ Edit</a>'
            '  <a href="{}" class="rk-btn rk-btn-delete" title="Delete Vehicle">🗑️ Delete</a>'
            '</div>',
            change_url,
            delete_url,
        )
    row_actions.short_description = "Actions"


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_reference',
        'customer_name',
        'registered_account',
        'car_info',
        'pickup_date',
        'return_date',
        'total_days',
        'total_amount_formatted',
        'status_badge',
        'inspection_summary',
        'created_at',
        'row_actions',
    )
    list_filter = ('status', 'pickup_date', 'return_date', 'pickup_location')
    search_fields = ('booking_reference', 'customer_name', 'customer_email', 'customer_phone', 'customer_driver_license')
    readonly_fields = ('booking_reference', 'created_at', 'updated_at', 'total_amount')
    list_per_page = 20
    inlines = [VehicleInspectionInline]

    def registered_account(self, obj):
        if obj.user:
            return format_html(
                '<span style="background: rgba(59, 130, 246, 0.18); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.35); padding: 3px 9px; border-radius: 12px; font-weight: 700; font-size: 11px;">@{}</span>',
                obj.user.username
            )
        return format_html('<span style="color: #64748b; font-size: 11px; font-weight: 600;">Guest</span>')
    registered_account.short_description = "Account"

    def car_info(self, obj):
        return f"{obj.car.display_name} ({obj.car.license_plate})"
    car_info.short_description = "Rented Car"

    def total_amount_formatted(self, obj):
        return f"KSh {obj.total_amount:,.2f}"
    total_amount_formatted.short_description = "Total"

    def status_badge(self, obj):
        badge_styles = {
            'PENDING': ('rgba(245, 158, 11, 0.18)', '#fcd34d', 'rgba(245, 158, 11, 0.4)', '⏳ Pending'),
            'CONFIRMED': ('rgba(16, 185, 129, 0.18)', '#6ee7b7', 'rgba(16, 185, 129, 0.4)', '✓ Confirmed'),
            'ACTIVE': ('rgba(59, 130, 246, 0.18)', '#93c5fd', 'rgba(59, 130, 246, 0.4)', '● Active Trip'),
            'COMPLETED': ('rgba(148, 163, 184, 0.18)', '#cbd5e1', 'rgba(148, 163, 184, 0.35)', '✓ Completed'),
            'CANCELLED': ('rgba(239, 68, 68, 0.18)', '#fca5a5', 'rgba(239, 68, 68, 0.4)', '✕ Cancelled'),
        }
        bg, text_c, border_c, label = badge_styles.get(
            obj.status, ('rgba(148, 163, 184, 0.18)', '#cbd5e1', 'rgba(148, 163, 184, 0.35)', obj.get_status_display())
        )
        return format_html(
            '<span class="rk-status-badge" style="background: {}; color: {}; border: 1px solid {}; font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px; display: inline-flex; align-items: center; gap: 4px;">{}</span>',
            bg, text_c, border_c, label
        )
    status_badge.short_description = "Status"

    def inspection_summary(self, obj):
        check_out = obj.inspections.filter(inspection_type='CHECK_OUT').exists()
        check_in = obj.inspections.filter(inspection_type='CHECK_IN').exists()
        if check_in:
            return format_html('<span style="color: #34d399; font-weight: 700; font-size: 11px;">✓ Complete (In &amp; Out)</span>')
        elif check_out:
            return format_html('<span style="color: #fbbf24; font-weight: 700; font-size: 11px;">⏳ Awaiting Check-In</span>')
        return format_html('<span style="color: #64748b; font-size: 11px;">Pending</span>')
    inspection_summary.short_description = "Inspections"

    def row_actions(self, obj):
        change_url = reverse('admin:rentals_booking_change', args=[obj.pk])
        delete_url = reverse('admin:rentals_booking_delete', args=[obj.pk])
        return format_html(
            '<div class="rk-row-actions">'
            '  <a href="{}" class="rk-btn rk-btn-edit" title="Edit Booking">✏️ Edit</a>'
            '  <a href="{}" class="rk-btn rk-btn-delete" title="Delete Booking">🗑️ Delete</a>'
            '</div>',
            change_url,
            delete_url,
        )
    row_actions.short_description = "Actions"


@admin.register(VehicleInspection)
class VehicleInspectionAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_type_badge',
        'car',
        'booking',
        'odometer_formatted',
        'fuel_level',
        'exterior_condition',
        'interior_condition',
        'inspected_by',
        'created_at',
    )
    list_filter = ('inspection_type', 'fuel_level', 'exterior_condition', 'interior_condition', 'created_at')
    search_fields = ('car__brand', 'car__model_name', 'car__license_plate', 'booking__booking_reference', 'damage_notes')

    def inspection_type_badge(self, obj):
        if obj.inspection_type == 'CHECK_OUT':
            return format_html(
                '<span class="rk-status-badge" style="background: rgba(59, 130, 246, 0.18); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">📤 Check-Out (Pick-Up)</span>'
            )
        return format_html(
            '<span class="rk-status-badge" style="background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">📥 Check-In (Return)</span>'
        )
    inspection_type_badge.short_description = "Type"

    def odometer_formatted(self, obj):
        return f"{obj.odometer_reading:,} km"
    odometer_formatted.short_description = "Odometer"


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = (
        'service_type',
        'car',
        'status_badge',
        'service_date',
        'next_service_due_date',
        'next_service_due_km',
        'cost_formatted',
        'service_provider',
        'overdue_indicator',
    )
    list_filter = ('status', 'service_type', 'service_date')
    search_fields = ('car__brand', 'car__model_name', 'car__license_plate', 'service_provider', 'notes')

    def cost_formatted(self, obj):
        return f"KSh {obj.cost:,.2f}"
    cost_formatted.short_description = "Cost"

    def status_badge(self, obj):
        badge_styles = {
            'SCHEDULED': ('rgba(245, 158, 11, 0.18)', '#fcd34d', 'rgba(245, 158, 11, 0.4)', '⏳ Scheduled'),
            'IN_PROGRESS': ('rgba(59, 130, 246, 0.18)', '#93c5fd', 'rgba(59, 130, 246, 0.4)', '⚙️ In Progress'),
            'COMPLETED': ('rgba(16, 185, 129, 0.18)', '#6ee7b7', 'rgba(16, 185, 129, 0.4)', '✓ Completed'),
            'CANCELLED': ('rgba(239, 68, 68, 0.18)', '#fca5a5', 'rgba(239, 68, 68, 0.4)', '✕ Cancelled'),
        }
        bg, text_c, border_c, label = badge_styles.get(
            obj.status, ('rgba(148, 163, 184, 0.18)', '#cbd5e1', 'rgba(148, 163, 184, 0.35)', obj.get_status_display())
        )
        return format_html(
            '<span class="rk-status-badge" style="background: {}; color: {}; border: 1px solid {}; font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">{}</span>',
            bg, text_c, border_c, label
        )
    status_badge.short_description = "Status"

    def overdue_indicator(self, obj):
        if obj.is_overdue:
            return format_html(
                '<span class="rk-status-badge" style="background: rgba(239, 68, 68, 0.18); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">⚠️ Overdue</span>'
            )
        return format_html(
            '<span class="rk-status-badge" style="background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); font-weight: 800; font-size: 11px; padding: 4px 10px; border-radius: 20px;">✓ On Schedule</span>'
        )
    overdue_indicator.short_description = "Schedule"


# ========================================================
# Custom Dashboard Index Context
# ========================================================
original_admin_index = admin.site.index

def custom_admin_index(request, extra_context=None):
    from decimal import Decimal
    extra = extra_context or {}
    total_cars = Car.objects.count()
    available_cars = Car.objects.filter(is_active=True).count()
    total_bookings = Booking.objects.count()
    active_bookings = Booking.objects.filter(status__in=['CONFIRMED', 'ACTIVE', 'PENDING']).count()
    total_inspections = VehicleInspection.objects.count()
    maintenance_records = MaintenanceRecord.objects.all()
    overdue_maintenance = sum(1 for m in maintenance_records if m.is_overdue)
    recent_bookings = Booking.objects.select_related('car', 'pickup_location').order_by('-created_at')[:5]
    recent_cars = Car.objects.select_related('category').order_by('-created_at')[:4]

    total_revenue = sum(
        (b.total_amount for b in Booking.objects.filter(status__in=['CONFIRMED', 'ACTIVE', 'COMPLETED'])),
        Decimal('0.00')
    )
    total_categories = Category.objects.count()
    total_locations = Location.objects.filter(is_active=True).count()
    total_users = User.objects.count()

    extra.update({
        'total_cars': total_cars,
        'available_cars': available_cars,
        'total_bookings': total_bookings,
        'active_bookings': active_bookings,
        'total_inspections': total_inspections,
        'overdue_maintenance': overdue_maintenance,
        'recent_bookings': recent_bookings,
        'recent_cars': recent_cars,
        'total_revenue': total_revenue,
        'total_categories': total_categories,
        'total_locations': total_locations,
        'total_users': total_users,
    })
    return original_admin_index(request, extra_context=extra)

admin.site.index = custom_admin_index
