from flask import Blueprint, request, jsonify, send_file, current_app
from flask_login import login_required, current_user
from models import db, Product, BlogPost, Job, Outlet, ContactMessage, NewsletterSubscriber, User, Role, UserPermission, ActivityLog, DashboardComponent

from models import (
    db, Product, BlogPost, Job, Outlet, ContactMessage, 
    NewsletterSubscriber, User, Role, UserPermission, ActivityLog, 
    DashboardComponent, TourPackage, TourBooking, TourAvailability, 
    TourPayment, TourInvoice, ReferralLink, ReferralClick, RoleComponent,
    JobCategory, JobApplication)
from permission_service import require_permission, has_permission
from services.qr_code_service import QRCodeService
from services.component_service import ComponentService
from services.activity_logger import log_activity
from datetime import datetime
import os
import json
import re
import secrets
import string
from email_service import email_service
from permission_service import get_user_permissions
from datetime import datetime, timedelta



admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')
 
# HELPER FUNCTIONS 

def user_has_component(component_key):
    """Check if current user has access to a component"""
    return ComponentService.user_can_access_component(component_key)

def is_valid_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None
 
# DASHBOARD CONFIG 

@admin_bp.route('/dashboard/config', methods=['GET'])
@login_required
def get_dashboard_config():
    """Get dashboard configuration for current user"""
    try:
        # Get all active components
        all_components = DashboardComponent.query.filter_by(is_active=True).order_by(DashboardComponent.order).all()
        
        #   Define role-based component visibility
        role_component_map = {
            'super_admin': {
                'exclude': ['partner-links', 'partner-analytics', 'partner-dashboard'],
                'include': []  # Include all except excluded
            },
            'admin': {
                'exclude': ['partner-links', 'partner-analytics', 'partner-dashboard', 'tour-staff'],
                'include': []
            },
            'tour_manager': {
                'exclude': [],
                'include': ['overview', 'tours', 'tour-packages', 'tour-calendar', 'tour-payments', 'tour-reports', 'tour-staff', 'bookings', 'profile']
            },
            'tour_assistant': {
                'exclude': [],
                'include': ['overview', 'tours', 'tour-calendar', 'bookings', 'profile']
            },
            'partner': {
                'exclude': [],
                'include': ['overview', 'partner-links', 'partner-analytics', 'partner-dashboard', 'profile']
            }
        }
        
        # Get the role config
        role_config = role_component_map.get(current_user.role, {'exclude': [], 'include': []})
        
        filtered_components = []
        for comp in all_components:
            comp_key = comp.key
            
            # Check if component should be excluded
            if comp_key in role_config.get('exclude', []):
                continue
            
            # If include list is not empty, only include those
            if role_config.get('include'):
                if comp_key in role_config.get('include', []):
                    filtered_components.append(comp.to_dict())
            else:
                # Include all except excluded
                filtered_components.append(comp.to_dict())
        
        
        return jsonify({
            'user': {
                'id': current_user.id,
                'email': current_user.email,
                'full_name': current_user.full_name,
                'role': current_user.role
            },
            'components': filtered_components,
            'permissions': get_user_permissions(current_user)
        }), 200
    except Exception as e:
        print(f"  Error: {e}")
        return jsonify({
            'user': {},
            'components': [],
            'permissions': {}
        }), 200






 
# DEBUG PERMISSIONS 

@admin_bp.route('/debug/permissions', methods=['GET'])
@login_required
def debug_permissions():
    """Get current user's permissions for frontend debugging"""
    try:
        resources = ['products', 'blog', 'jobs', 'outlets', 'users', 'partners', 'referrals', 
                     'statistics', 'contacts', 'newsletter', 'tours', 'bookings', 'tour_settings',
                     'roles', 'permissions', 'components', 'profile', 'activities']
        actions = ['create', 'read', 'update', 'delete', 'approve', 'reject']
        
        permissions = {}
        for resource in resources:
            permissions[resource] = {}
            for action in actions:
                permissions[resource][action] = has_permission(current_user, resource, action)
        
        components = ComponentService.get_user_components()
        
        return jsonify({
            'user_id': current_user.id,
            'email': current_user.email,
            'full_name': current_user.full_name,
            'role': current_user.role,
            'is_super_admin': current_user.is_super_admin(),
            'permissions': permissions,
            'components': [c.to_dict() for c in components]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500




# OVERVIEW DASHBOARD

@admin_bp.route('/dashboard/overview', methods=['GET'])
@login_required
def get_dashboard_overview():
    """Get dashboard overview data with real revenue calculation"""
    try:
        from models import Product, BlogPost, Job, User, TourBooking, TourPackage, ActivityLog
        from datetime import datetime, timedelta
        
        # Get counts
        total_products = Product.query.filter_by(is_active=True).count()
        total_jobs = Job.query.filter_by(is_active=True).count()
        total_tours = TourPackage.query.filter_by(is_active=True).count()
        total_partners = User.query.filter_by(role='partner', is_active=True).count()
        
        # Booking stats
        total_bookings = TourBooking.query.count()
        pending_bookings = TourBooking.query.filter_by(status='pending').count()
        confirmed_bookings = TourBooking.query.filter_by(status='confirmed').count()
        completed_bookings = TourBooking.query.filter_by(status='completed').count()
        commitment_pending = TourBooking.query.filter_by(status='commitment_pending').count()
        cleared_bookings = TourBooking.query.filter_by(status='cleared').count()
        
        #   Calculate revenue the same way as tour reports
        completed_tours = TourBooking.query.filter_by(status='completed').all()
        total_revenue = sum(tour.total_amount for tour in completed_tours) if completed_tours else 0
        
        #   Also calculate revenue from cleared bookings (if you want to include them)
        cleared_tours = TourBooking.query.filter_by(status='cleared').all()
        cleared_revenue = sum(tour.total_amount for tour in cleared_tours) if cleared_tours else 0
        
        # Upcoming tours (next 7 days)
        today = datetime.utcnow().date()
        next_week = today + timedelta(days=7)
        upcoming_tours = TourBooking.query.filter(
            TourBooking.tour_date >= today,
            TourBooking.tour_date <= next_week,
            TourBooking.status.in_(['confirmed', 'commitment_pending', 'cleared'])
        ).count()
        
        # Recent activities (last 10)
        recent_activities = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(10).all()
        
        # Recent jobs (last 5)
        recent_jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).limit(5).all()
        
        # Recent partners (last 5)
        recent_partners = User.query.filter_by(role='partner').order_by(User.created_at.desc()).limit(5).all()
        
        # Recent products (last 5)
        recent_products = Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).limit(5).all()
        
        # Recent blog posts (last 5)
        recent_blogs = BlogPost.query.filter_by(status='published').order_by(BlogPost.created_at.desc()).limit(5).all()
        
        return jsonify({
            'total_products': total_products,
            'total_jobs': total_jobs,
            'total_tours': total_tours,
            'total_partners': total_partners,
            'total_bookings': total_bookings,
            'pending_bookings': pending_bookings,
            'confirmed_bookings': confirmed_bookings,
            'completed_bookings': completed_bookings,
            'commitment_pending': commitment_pending,
            'cleared_bookings': cleared_bookings,
            'total_revenue': total_revenue,  #   Revenue from completed bookings
            'cleared_revenue': cleared_revenue,  #   Revenue from cleared bookings
            'upcoming_tours': upcoming_tours,
            'recent_activities': [{
                'id': a.id,
                'action': a.action,
                'description': a.description,
                'created_at': a.created_at.isoformat() if a.created_at else None
            } for a in recent_activities],
            'recent_jobs': [{
                'id': j.id,
                'title': j.title,
                'location': j.location,
                'is_active': j.is_active,
                'views_count': j.views_count,
                'applications_count': j.applications_count,
                'created_at': j.created_at.isoformat() if j.created_at else None
            } for j in recent_jobs],
            'recent_partners': [{
                'id': p.id,
                'full_name': p.full_name,
                'email': p.email,
                'is_active': p.is_active,
                'created_at': p.created_at.isoformat() if p.created_at else None
            } for p in recent_partners],
            'recent_products': [{
                'id': p.id,
                'name': p.name,
                'category': p.category,
                'image_url': p.image_url,
                'created_at': p.created_at.isoformat() if p.created_at else None
            } for p in recent_products],
            'recent_blogs': [{
                'id': b.id,
                'title': b.title,
                'excerpt': b.excerpt,
                'featured_image': b.featured_image,
                'status': b.status,
                'created_at': b.created_at.isoformat() if b.created_at else None
            } for b in recent_blogs],
            'upcoming_tours_list': [{
                'id': t.id,
                'customer_name': t.customer_name,
                'tour_date': t.tour_date.isoformat() if t.tour_date else None,
                'people_count': t.people_count,
                'status': t.status
            } for t in TourBooking.query.filter(
                TourBooking.tour_date >= today,
                TourBooking.tour_date <= next_week,
                TourBooking.status.in_(['confirmed', 'commitment_pending', 'cleared'])
            ).order_by(TourBooking.tour_date.asc()).limit(5).all()]
        }), 200
        
    except Exception as e:
        print(f"  Error in get_dashboard_overview: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
        
        
# PRODUCTS

@admin_bp.route('/products', methods=['GET'])
@login_required
def get_products():
    """Get all products for admin"""
    try:
        if not user_has_component('products'):
            return jsonify({'error': 'Access denied'}), 403
        products = Product.query.all()
        return jsonify([p.to_dict() for p in products]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/products', methods=['POST'])
@login_required
@require_permission('products', 'create')
def create_product():
    """Create a new product"""
    try:
        if not user_has_component('products'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        slug = Product.generate_slug(data['name'])
        
        product = Product(
            name=data['name'],
            slug=slug,
            category=data.get('category'),
            description=data['description'],
            benefits=data.get('benefits'),
            packaging_sizes=data.get('packaging_sizes'),
            nutritional_info=data.get('nutritional_info'),
            ingredients=data.get('ingredients'),
            image_url=data.get('image_url'),
            featured=data.get('featured', False)
        )
        db.session.add(product)
        db.session.commit()
        
        from services.qr_code_service import QRCodeService
        qr_service = QRCodeService()
        qr_service.regenerate_product_qr(product)
        db.session.commit()
        
        return jsonify({'message': 'Product created', 'id': product.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/products/<int:id>', methods=['PUT'])
@login_required
@require_permission('products', 'update')
def update_product(id):
    """Update a product"""
    try:
        if not user_has_component('products'):
            return jsonify({'error': 'Access denied'}), 403
        
        product = Product.query.get_or_404(id)
        data = request.json
        
        for key, value in data.items():
            if hasattr(product, key) and key not in ['id', 'created_at', 'updated_at', 'slug']:
                setattr(product, key, value)
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'Product updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/products/<int:id>', methods=['DELETE'])
@login_required
@require_permission('products', 'delete')
def delete_product(id):
    """Delete a product"""
    try:
        if not user_has_component('products'):
            return jsonify({'error': 'Access denied'}), 403
        
        product = Product.query.get_or_404(id)
        db.session.delete(product)
        db.session.commit()
        return jsonify({'message': 'Product deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/products/<int:id>/regenerate-qr', methods=['POST'])
@login_required
def regenerate_product_qr(id):
    """Regenerate QR code for a product"""
    try:
        if not user_has_component('products'):
            return jsonify({'error': 'Access denied'}), 403
        
        product = Product.query.get_or_404(id)
        qr_service = QRCodeService()
        qr_url = qr_service.regenerate_product_qr(product)
        db.session.commit()
        
        return jsonify({
            'message': 'QR code regenerated successfully',
            'qr_code_url': qr_url
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
 
# BLOG 

@admin_bp.route('/blog', methods=['GET'])
@login_required
def get_blog_posts():
    """Get all blog posts for admin"""
    try:
        if not user_has_component('blog'):
            return jsonify({'error': 'Access denied'}), 403
        
        posts = BlogPost.query.order_by(BlogPost.created_at.desc()).all()
        return jsonify([{
            'id': p.id,
            'title': p.title,
            'slug': p.slug,
            'excerpt': p.excerpt,
            'content': p.content,
            'featured_image': p.featured_image,
            'views': p.views,
            'status': p.status,
            'author': p.author.full_name if p.author else 'Admin',
            'author_id': p.author_id,
            'created_at': p.created_at.isoformat() if p.created_at else None,
            'updated_at': p.updated_at.isoformat() if p.updated_at else None
        } for p in posts]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/blog', methods=['POST'])
@login_required
@require_permission('blog', 'create')
def create_blog_post():
    """Create a new blog post"""
    try:
        if not user_has_component('blog'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        if not data.get('title') or not data.get('slug') or not data.get('content'):
            return jsonify({'error': 'Title, slug, and content are required'}), 400
        
        post = BlogPost(
            title=data['title'],
            slug=data['slug'],
            excerpt=data.get('excerpt', ''),
            content=data['content'],
            featured_image=data.get('featured_image', ''),
            status=data.get('status', 'draft'),
            author_id=current_user.id
        )
        db.session.add(post)
        db.session.commit()
        return jsonify({'message': 'Blog post created', 'id': post.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/blog/<int:id>', methods=['PUT'])
@login_required
@require_permission('blog', 'update')
def update_blog_post(id):
    """Update a blog post"""
    try:
        if not user_has_component('blog'):
            return jsonify({'error': 'Access denied'}), 403
        
        post = BlogPost.query.get_or_404(id)
        data = request.json
        
        allowed_fields = ['title', 'slug', 'excerpt', 'content', 'featured_image', 'status']
        for key, value in data.items():
            if key in allowed_fields:
                setattr(post, key, value)
        
        post.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'Blog post updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/blog/<int:id>', methods=['DELETE'])
@login_required
@require_permission('blog', 'delete')
def delete_blog_post(id):
    """Delete a blog post"""
    try:
        if not user_has_component('blog'):
            return jsonify({'error': 'Access denied'}), 403
        
        post = BlogPost.query.get_or_404(id)
        db.session.delete(post)
        db.session.commit()
        return jsonify({'message': 'Blog post deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/blog/<int:id>/status', methods=['PUT'])
@login_required
@require_permission('blog', 'update')
def update_blog_status(id):
    """Update blog post status"""
    try:
        if not user_has_component('blog'):
            return jsonify({'error': 'Access denied'}), 403
        
        post = BlogPost.query.get_or_404(id)
        data = request.json
        new_status = data.get('status')
        
        if new_status not in ['published', 'draft']:
            return jsonify({'error': 'Invalid status'}), 400
        
        post.status = new_status
        post.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': f'Blog post {new_status}'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


 
# JOBS MANAGEMENT 

@admin_bp.route('/jobs', methods=['GET'])
@login_required
def get_jobs():
    """Get all jobs for admin"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        jobs = Job.query.order_by(Job.created_at.desc()).all()
        
        return jsonify([{
            'id': j.id,
            'title': j.title,
            'slug': j.slug,
            'category_id': j.category_id,
            'category': j.category.name if j.category else None,
            'location': j.location,
            'type': j.type,
            'experience_level': j.experience_level,
            'salary_range': j.salary_range,
            'description': j.description,
            'requirements': j.requirements,
            'responsibilities': j.responsibilities,
            'benefits': j.benefits,
            'application_deadline': j.application_deadline.isoformat() if j.application_deadline else None,
            'is_active': j.is_active,
            'is_featured': j.is_featured,
            'views_count': j.views_count,
            'applications_count': j.applications_count,
            'created_at': j.created_at.isoformat() if j.created_at else None,
            'updated_at': j.updated_at.isoformat() if j.updated_at else None
        } for j in jobs]), 200
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/jobs', methods=['POST'])
@login_required
@require_permission('jobs', 'create')
def create_job():
    """Create a new job"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        # Validate required fields
        required_fields = ['title', 'description', 'requirements']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Generate slug
        slug = data.get('slug')
        if not slug:
            slug = data['title'].lower().replace(' ', '-')
            # Ensure uniqueness
            counter = 1
            while Job.query.filter_by(slug=slug).first():
                slug = f"{data['title'].lower().replace(' ', '-')}-{counter}"
                counter += 1
        
        job = Job(
            title=data['title'],
            slug=slug,
            category_id=data.get('category_id'),
            location=data.get('location'),
            type=data.get('type'),
            experience_level=data.get('experience_level'),
            salary_range=data.get('salary_range'),
            description=data['description'],
            requirements=data['requirements'],
            responsibilities=data.get('responsibilities'),
            benefits=data.get('benefits'),
            application_deadline=datetime.fromisoformat(data['application_deadline']) if data.get('application_deadline') else None,
            is_active=data.get('is_active', True),
            is_featured=data.get('is_featured', False),
            created_by=current_user.id
        )
        db.session.add(job)
        db.session.commit()
        
        return jsonify({'message': 'Job created', 'id': job.id, 'job': job.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/jobs/<int:id>', methods=['PUT'])
@login_required
@require_permission('jobs', 'update')
def update_job(id):
    """Update a job"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        job = Job.query.get_or_404(id)
        data = request.json
        
        updatable_fields = ['title', 'slug', 'category_id', 'location', 'type', 
                           'experience_level', 'salary_range', 'description', 
                           'requirements', 'responsibilities', 'benefits',
                           'application_deadline', 'is_active', 'is_featured']
        
        for field in updatable_fields:
            if field in data:
                if field == 'application_deadline' and data[field]:
                    value = datetime.fromisoformat(data[field])
                else:
                    value = data[field]
                setattr(job, field, value)
        
        job.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Job updated', 'job': job.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/jobs/<int:id>', methods=['DELETE'])
@login_required
@require_permission('jobs', 'delete')
def delete_job(id):
    """Delete a job"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        job = Job.query.get_or_404(id)
        
        # Delete associated applications first
        for app in job.applications:
            db.session.delete(app)
        
        db.session.delete(job)
        db.session.commit()
        
        return jsonify({'message': 'Job deleted'}), 200
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500





 
# JOB CATEGORIES 

@admin_bp.route('/job-categories', methods=['GET'])
@login_required
def get_job_categories():
    """Get all job categories for admin"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        
        categories = JobCategory.query.order_by(JobCategory.name).all()
      
        
        return jsonify([c.to_dict() for c in categories]), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/job-categories', methods=['POST'])
@login_required
@require_permission('jobs', 'create')
def create_job_category():
    """Create a new job category"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        if not data.get('name'):
            return jsonify({'error': 'Name is required'}), 400
        
        # Generate slug
        import re
        slug = re.sub(r'[^a-z0-9-]', '-', data['name'].lower().replace(' ', '-'))
        slug = re.sub(r'-+', '-', slug).strip('-')
        
        # Ensure uniqueness
        counter = 1
        original_slug = slug
        while JobCategory.query.filter_by(slug=slug).first():
            slug = f"{original_slug}-{counter}"
            counter += 1
        
        category = JobCategory(
            name=data['name'],
            slug=slug,
            description=data.get('description'),
            icon=data.get('icon'),
            is_active=data.get('is_active', True)
        )
        db.session.add(category)
        db.session.commit()
        
        return jsonify({
            'message': 'Category created',
            'category': category.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/job-categories/<int:category_id>', methods=['PUT'])
@login_required
@require_permission('jobs', 'update')
def update_job_category(category_id):
    """Update a job category"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        category = JobCategory.query.get_or_404(category_id)
        data = request.json
        
        if 'name' in data and data['name'] != category.name:
            category.name = data['name']
            import re
            slug = re.sub(r'[^a-z0-9-]', '-', data['name'].lower().replace(' ', '-'))
            slug = re.sub(r'-+', '-', slug).strip('-')
            # Ensure uniqueness
            counter = 1
            original_slug = slug
            while JobCategory.query.filter_by(slug=slug).first() and slug != category.slug:
                slug = f"{original_slug}-{counter}"
                counter += 1
            category.slug = slug
        
        if 'description' in data:
            category.description = data['description']
        if 'icon' in data:
            category.icon = data['icon']
        if 'is_active' in data:
            category.is_active = data['is_active']
        
        category.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Category updated',
            'category': category.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/job-categories/<int:category_id>', methods=['DELETE'])
@login_required
@require_permission('jobs', 'delete')
def delete_job_category(category_id):
    """Delete a job category"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        category = JobCategory.query.get_or_404(category_id)
        
        # Check if category has jobs
        job_count = Job.query.filter_by(category_id=category_id).count()
        if job_count > 0:
            return jsonify({'error': f'Cannot delete category with {job_count} existing jobs'}), 400
        
        db.session.delete(category)
        db.session.commit()
        return jsonify({'message': 'Category deleted'}), 200
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


 
# JOB APPLICATIONS 

@admin_bp.route('/applications', methods=['GET'])
@login_required
def get_job_applications():
    """Get all job applications for admin"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        status = request.args.get('status')
        job_id = request.args.get('job_id', type=int)
        
        query = JobApplication.query
        
        if status:
            query = query.filter_by(status=status)
        if job_id:
            query = query.filter_by(job_id=job_id)
        
        applications = query.order_by(JobApplication.applied_at.desc()).all()
        
        return jsonify([{
            'id': a.id,
            'job_id': a.job_id,
            'job_title': a.job.title if a.job else None,
            'first_name': a.first_name,
            'last_name': a.last_name,
            'full_name': a.get_full_name(),
            'email': a.email,
            'phone': a.phone,
            'cover_letter': a.cover_letter,
            'cv_url': a.cv_url,
            'portfolio_url': a.portfolio_url,
            'linkedin_url': a.linkedin_url,
            'status': a.status,
            'admin_notes': a.admin_notes,
            'rating': a.rating,
            'applied_at': a.applied_at.isoformat() if a.applied_at else None
        } for a in applications]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/applications/<int:application_id>', methods=['GET'])
@login_required
def get_job_application(application_id):
    """Get a single job application"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        application = JobApplication.query.get_or_404(application_id)
        return jsonify({
            'id': application.id,
            'job_id': application.job_id,
            'job_title': application.job.title if application.job else None,
            'first_name': application.first_name,
            'last_name': application.last_name,
            'full_name': application.get_full_name(),
            'email': application.email,
            'phone': application.phone,
            'cover_letter': application.cover_letter,
            'cv_url': application.cv_url,
            'portfolio_url': application.portfolio_url,
            'linkedin_url': application.linkedin_url,
            'status': application.status,
            'admin_notes': application.admin_notes,
            'rating': application.rating,
            'applied_at': application.applied_at.isoformat() if application.applied_at else None
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/applications/<int:application_id>/status', methods=['PUT'])
@login_required
@require_permission('jobs', 'update')
def update_job_application_status(application_id):
    """Update job application status"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        application = JobApplication.query.get_or_404(application_id)
        data = request.json
        new_status = data.get('status')
        
        valid_statuses = ['pending', 'reviewed', 'shortlisted', 'rejected', 'hired']
        if new_status not in valid_statuses:
            return jsonify({'error': 'Invalid status'}), 400
        
        application.status = new_status
        application.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': f'Application {new_status}'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/applications/<int:application_id>/reply', methods=['POST'])
@login_required
@require_permission('jobs', 'update')
def reply_to_job_application(application_id):
    """Reply to a job application"""
    try:
        if not user_has_component('jobs'):
            return jsonify({'error': 'Access denied'}), 403
        
        application = JobApplication.query.get_or_404(application_id)
        data = request.json
        reply_message = data.get('reply')
        
        if not reply_message:
            return jsonify({'error': 'Reply message is required'}), 400
        
        application.admin_reply = reply_message
        application.replied_at = datetime.utcnow()
        application.replied_by = current_user.id
        db.session.commit()
        
        return jsonify({'message': 'Reply sent'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500




 
# OUTLETS 

@admin_bp.route('/outlets', methods=['GET'])
@login_required
def get_outlets():
    """Get all outlets for admin"""
    try:
        if not user_has_component('outlets'):
            return jsonify({'error': 'Access denied'}), 403
        
        outlets = Outlet.query.order_by(Outlet.display_order, Outlet.name).all()
        return jsonify([{
            'id': o.id,
            'name': o.name,
            'category': o.category,
            'description': o.description,
            'address': o.address,
            'city': o.city,
            'latitude': o.latitude,
            'longitude': o.longitude,
            'phone': o.phone,
            'email': o.email,
            'working_hours': o.working_hours,
            'services': o.get_services_list(),
            'is_active': o.is_active,
            'display_order': o.display_order,
            'created_at': o.created_at.isoformat() if o.created_at else None
        } for o in outlets]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/outlets', methods=['POST'])
@login_required
@require_permission('outlets', 'create')
def create_outlet():
    """Create a new outlet"""
    try:
        if not user_has_component('outlets'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        required_fields = ['name', 'category', 'address', 'latitude', 'longitude']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        outlet = Outlet(
            name=data['name'],
            category=data['category'],
            description=data.get('description', ''),
            address=data['address'],
            city=data.get('city', ''),
            latitude=float(data['latitude']),
            longitude=float(data['longitude']),
            phone=data.get('phone', ''),
            email=data.get('email', ''),
            working_hours=data.get('working_hours', ''),
            is_active=data.get('is_active', True),
            display_order=data.get('display_order', 0)
        )
        
        if data.get('services'):
            outlet.set_services_list(data['services'])
        
        db.session.add(outlet)
        db.session.commit()
        return jsonify({'message': 'Outlet created', 'id': outlet.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/outlets/<int:id>', methods=['PUT'])
@login_required
@require_permission('outlets', 'update')
def update_outlet(id):
    """Update an outlet"""
    try:
        if not user_has_component('outlets'):
            return jsonify({'error': 'Access denied'}), 403
        
        outlet = Outlet.query.get_or_404(id)
        data = request.json
        
        updatable_fields = ['name', 'category', 'description', 'address', 'city',
                           'latitude', 'longitude', 'phone', 'email', 'working_hours',
                           'is_active', 'display_order']
        
        for field in updatable_fields:
            if field in data:
                if field in ['latitude', 'longitude']:
                    setattr(outlet, field, float(data[field]))
                else:
                    setattr(outlet, field, data[field])
        
        if 'services' in data:
            outlet.set_services_list(data['services'])
        
        outlet.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'Outlet updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/outlets/<int:id>', methods=['DELETE'])
@login_required
@require_permission('outlets', 'delete')
def delete_outlet(id):
    """Delete an outlet"""
    try:
        if not user_has_component('outlets'):
            return jsonify({'error': 'Access denied'}), 403
        
        outlet = Outlet.query.get_or_404(id)
        db.session.delete(outlet)
        db.session.commit()
        return jsonify({'message': 'Outlet deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
 
# CONTACT MESSAGES 

@admin_bp.route('/contacts', methods=['GET'])
@login_required
def get_contacts():
    """Get all contact messages"""
    try:
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        contacts = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
        return jsonify([c.to_dict() for c in contacts]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/contacts/stats', methods=['GET'])
@login_required
def get_contact_stats():
    """Get contact message statistics"""
    try:
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        total = ContactMessage.query.count()
        unread = ContactMessage.query.filter_by(status='unread').count()
        read = ContactMessage.query.filter_by(status='read').count()
        replied = ContactMessage.query.filter_by(status='replied').count()
        archived = ContactMessage.query.filter_by(status='archived').count()
        
        return jsonify({
            'total': total,
            'unread': unread,
            'read': read,
            'replied': replied,
            'archived': archived
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/contacts/<int:id>', methods=['GET'])
@login_required
def get_contact(id):
    """Get a single contact message"""
    try:
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        contact = ContactMessage.query.get_or_404(id)
        return jsonify(contact.to_dict()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/contacts/<int:contact_id>/reply', methods=['POST'])
@login_required
@require_permission('contacts', 'update')
def reply_to_contact(contact_id):
    """Reply to a contact message"""
    try:
        # Check if user has access to contacts component
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get the contact message
        contact = ContactMessage.query.get_or_404(contact_id)
        
        # Get reply data
        data = request.json
        reply_message = data.get('reply_message', '').strip()
        
        if not reply_message:
            return jsonify({'error': 'Reply message is required'}), 400
        
        # Update contact status
        contact.status = 'replied'
        contact.admin_reply = reply_message
        contact.replied_at = datetime.utcnow()
        contact.replied_by = current_user.id
        
        # Send email reply
        try:
            from email_service import email_service
            email_service.send_contact_reply(
                contact_name=contact.name,
                contact_email=contact.email,
                subject=f"Re: {contact.subject}",
                reply_message=reply_message
            )
        except Exception as e:
            print(f"  Failed to send reply email: {e}")
            # Still save the reply even if email fails
        
        db.session.commit()
        
        # Log activity
        log_activity(
            user=current_user,
            action='reply',
            resource_type='contact',
            resource_id=contact_id,
            description=f'Replied to contact message from {contact.name}'
        )
        
        return jsonify({
            'message': 'Reply sent successfully',
            'contact': {
                'id': contact.id,
                'status': contact.status,
                'admin_reply': contact.admin_reply,
                'replied_at': contact.replied_at.isoformat() if contact.replied_at else None,
                'replied_by': current_user.full_name
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error in reply_to_contact: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/contacts/<int:id>/status', methods=['PUT'])
@login_required
@require_permission('contacts', 'update')
def update_contact_status(id):
    """Update contact message status"""
    try:
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        contact = ContactMessage.query.get_or_404(id)
        data = request.json
        new_status = data.get('status')
        
        if new_status not in ['unread', 'read', 'replied', 'archived']:
            return jsonify({'error': 'Invalid status'}), 400
        
        contact.status = new_status
        db.session.commit()
        return jsonify({'message': 'Contact status updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/contacts/<int:id>', methods=['DELETE'])
@login_required
@require_permission('contacts', 'delete')
def delete_contact(id):
    """Delete a contact message"""
    try:
        if not user_has_component('contacts'):
            return jsonify({'error': 'Access denied'}), 403
        
        contact = ContactMessage.query.get_or_404(id)
        db.session.delete(contact)
        db.session.commit()
        return jsonify({'message': 'Contact deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
 
# NEWSLETTER 



@admin_bp.route('/newsletter/subscribers', methods=['GET'])
@login_required
def get_newsletter_subscribers():
    """Get all newsletter subscribers with pagination and search"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '')
        status = request.args.get('status', 'all')
        
        # Build query
        query = NewsletterSubscriber.query
        
        # Apply search filter
        if search:
            query = query.filter(
                db.or_(
                    NewsletterSubscriber.name.ilike(f'%{search}%'),
                    NewsletterSubscriber.email.ilike(f'%{search}%')
                )
            )
        
        # Apply status filter
        if status == 'active':
            query = query.filter_by(is_active=True)
        elif status == 'inactive':
            query = query.filter_by(is_active=False)
        
        # Order by subscribed_at desc
        query = query.order_by(NewsletterSubscriber.subscribed_at.desc())
        
        # Paginate
        paginated = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Format response with data and pagination
        subscribers_data = [{
            'id': s.id,
            'name': s.name,
            'email': s.email,
            'is_active': s.is_active,
            'subscribed_at': s.subscribed_at.isoformat() if s.subscribed_at else None,
            'last_sent': s.last_sent.isoformat() if hasattr(s, 'last_sent') and s.last_sent else None
        } for s in paginated.items]
        
        return jsonify({
            'data': subscribers_data,
            'pagination': {
                'current_page': paginated.page,
                'total_pages': paginated.pages,
                'total_items': paginated.total,
                'has_next': paginated.has_next,
                'has_prev': paginated.has_prev
            }
        }), 200
        
    except Exception as e:
        print(f"  Error in get_newsletter_subscribers: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'data': [],
            'pagination': {
                'current_page': 1,
                'total_pages': 1,
                'total_items': 0,
                'has_next': False,
                'has_prev': False
            }
        }), 200


@admin_bp.route('/newsletter/subscribers/stats', methods=['GET'])
@login_required
def get_subscriber_stats():
    """Get newsletter statistics"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        total = NewsletterSubscriber.query.count()
        active = NewsletterSubscriber.query.filter_by(is_active=True).count()
        inactive = NewsletterSubscriber.query.filter_by(is_active=False).count()
        
        from datetime import timedelta
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        new_last_30 = NewsletterSubscriber.query.filter(
            NewsletterSubscriber.subscribed_at >= thirty_days_ago
        ).count()
        
        return jsonify({
            'total': total,
            'active': active,
            'inactive': inactive,
            'new_last_30_days': new_last_30
        }), 200
    except Exception as e:
        return jsonify({
            'total': 0,
            'active': 0,
            'inactive': 0,
            'new_last_30_days': 0
        }), 500


@admin_bp.route('/newsletter/subscribers/<int:subscriber_id>', methods=['DELETE'])
@login_required
@require_permission('newsletter', 'delete')
def delete_subscriber(subscriber_id):
    """Delete a subscriber"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        subscriber = NewsletterSubscriber.query.get_or_404(subscriber_id)
        db.session.delete(subscriber)
        db.session.commit()
        
        log_activity(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action='delete',
            resource_type='newsletter',
            resource_id=subscriber_id,
            description=f'Deleted newsletter subscriber: {subscriber.email}'
        )
        
        return jsonify({'message': 'Subscriber deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/newsletter/subscribers/<int:subscriber_id>/toggle', methods=['PUT'])
@login_required
@require_permission('newsletter', 'update')
def toggle_subscriber_status(subscriber_id):
    """Toggle subscriber active status"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        subscriber = NewsletterSubscriber.query.get_or_404(subscriber_id)
        subscriber.is_active = not subscriber.is_active
        db.session.commit()
        
        status = 'activated' if subscriber.is_active else 'deactivated'
        log_activity(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action='toggle',
            resource_type='newsletter',
            resource_id=subscriber_id,
            description=f'{status} newsletter subscriber: {subscriber.email}'
        )
        
        return jsonify({'message': f'Subscriber {status}'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/newsletter/send', methods=['POST'])
@login_required
@require_permission('newsletter', 'create')
def send_newsletter():
    """Send newsletter to all active subscribers"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        subject = data.get('subject', '').strip()
        content = data.get('content', '').strip()
        is_test = data.get('is_test', False)
        test_email = data.get('test_email', '')
        
        if not subject or not content:
            return jsonify({'error': 'Subject and content are required'}), 400
        
        if is_test and not test_email:
            return jsonify({'error': 'Test email address required'}), 400
        
        frontend_url = current_app.config.get('FRONTEND_URL', 'http://localhost:5173')
        
        if is_test:
            unsubscribe_token = secrets.token_urlsafe(32)
            html = build_newsletter_html(subject, content, test_email, unsubscribe_token, frontend_url)
            email_service._send_email(test_email, f"[TEST] {subject}", html)
            return jsonify({'message': 'Test email sent'}), 200
        
        subscribers = NewsletterSubscriber.query.filter_by(is_active=True).all()
        
        if not subscribers:
            return jsonify({'error': 'No active subscribers'}), 400
        
        sent_count = 0
        failed_count = 0
        
        for subscriber in subscribers:
            try:
                unsubscribe_token = secrets.token_urlsafe(32)
                html = build_newsletter_html(subject, content, subscriber.email, unsubscribe_token, frontend_url)
                
                if email_service._send_email(subscriber.email, subject, html):
                    sent_count += 1
                    subscriber.last_sent = datetime.utcnow()
                else:
                    failed_count += 1
            except Exception as e:
                failed_count += 1
        
        db.session.commit()
        
        log_activity(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action='send_newsletter',
            resource_type='newsletter',
            resource_id=0,
            description=f'Sent newsletter "{subject}" to {sent_count} subscribers'
        )
        
        return jsonify({
            'message': f'Newsletter sent to {sent_count} subscribers',
            'sent': sent_count,
            'failed': failed_count
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

def build_newsletter_html(subject, content, email, unsubscribe_token, frontend_url):
    """Build HTML for newsletter email"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{subject}</title>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #1e3a8a, #3b82f6); color: white; padding: 30px; text-align: center; }}
            .content {{ padding: 30px; background: #f9fafb; }}
            .footer {{ padding: 20px; text-align: center; color: #666; font-size: 12px; border-top: 1px solid #ddd; }}
            .unsubscribe {{ color: #f59e0b; text-decoration: none; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>Meru Dairy Newsletter</h2>
            </div>
            <div class="content">
                <h3>{subject}</h3>
                <div style="white-space: pre-wrap;">{content}</div>
            </div>
            <div class="footer">
                <p>Meru Central Dairy Co-operative Union Ltd</p>
                <p><a href="{frontend_url}/unsubscribe?email={email}&token={unsubscribe_token}" class="unsubscribe">Unsubscribe</a> from future emails</p>
            </div>
        </div>
    </body>
    </html>
    """

@admin_bp.route('/newsletter/export', methods=['GET'])
@login_required
def export_subscribers():
    """Export subscribers to CSV"""
    try:
        if not user_has_component('newsletter'):
            return jsonify({'error': 'Access denied'}), 403
        
        import csv
        from io import StringIO
        
        subscribers = NewsletterSubscriber.query.filter_by(is_active=True).order_by(NewsletterSubscriber.subscribed_at.desc()).all()
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['Name', 'Email', 'Subscribed Date', 'Status'])
        
        for sub in subscribers:
            writer.writerow([
                sub.name or '',
                sub.email,
                sub.subscribed_at.strftime('%Y-%m-%d %H:%M:%S') if sub.subscribed_at else '',
                'Active' if sub.is_active else 'Inactive'
            ])
        
        return jsonify({
            'csv_content': output.getvalue(),
            'filename': f'newsletter_subscribers_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
 
# TOUR MANAGEMENT 



@admin_bp.route('/tour/bookings', methods=['GET'])
@login_required
def get_all_bookings():
    """Get all bookings with filters including approver info"""
    try:
        status = request.args.get('status')
        package_id = request.args.get('package_id', type=int)
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        per_page = request.args.get('per_page', type=int, default=20)
        page = request.args.get('page', type=int, default=1)
        
        query = TourBooking.query
        
        if status:
            query = query.filter_by(status=status)
        if package_id:
            query = query.filter_by(package_id=package_id)
        if date_from:
            query = query.filter(TourBooking.tour_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(TourBooking.tour_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        query = query.order_by(TourBooking.created_at.desc())
        
        total = query.count()
        bookings = query.offset((page - 1) * per_page).limit(per_page).all()
        
        #   Include approver info in response
        booking_data = []
        for b in bookings:
            booking_dict = b.to_dict(include_package=True)
            #   Add approved_by fields - check both the relationship and the notes
            booking_dict['approved_by'] = b.approved_by
            booking_dict['approved_by_name'] = b.approved_by_user.full_name if b.approved_by_user else None
            booking_dict['approved_at'] = b.approved_at.isoformat() if b.approved_at else None
            
            #   If approved_by_name is None but notes contain approval info, extract it
            if not booking_dict['approved_by_name'] and b.notes and 'Approved by' in b.notes:
                import re
                match = re.search(r'Approved by (.*?) on', b.notes)
                if match:
                    booking_dict['approved_by_name'] = match.group(1)
            
            booking_data.append(booking_dict)
        
        return jsonify({
            'bookings': booking_data,
            'count': len(booking_data),
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }), 200
    except Exception as e:
        print(f"  Error in get_all_bookings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/bookings/<int:id>', methods=['GET'])
@login_required
def get_tour_booking(id):
    """Get a single tour booking"""
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        booking = TourBooking.query.get_or_404(id)
        return jsonify(booking.to_dict(include_package=True)), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/bookings/<int:booking_id>', methods=['GET'])
@login_required
def get_booking(booking_id):
    """Get a single booking by ID with approver info"""
    try:
        booking = TourBooking.query.get_or_404(booking_id)
        booking_dict = booking.to_dict(include_package=True)
        
        #   Get approver info from the relationship
        if booking.approved_by:
            approver = User.query.get(booking.approved_by)
            booking_dict['approved_by'] = booking.approved_by
            booking_dict['approved_by_name'] = approver.full_name if approver else None
            booking_dict['approved_at'] = booking.approved_at.isoformat() if booking.approved_at else None
        else:
            #   If approved_by is not set but notes contain approval info, extract it
            if booking.notes and 'Approved by' in booking.notes:
                import re
                match = re.search(r'Approved by ([^\n]+)', booking.notes)
                if match:
                    approver_name = match.group(1).strip()
                    booking_dict['approved_by_name'] = approver_name
                    # Also try to find the user by name
                    user = User.query.filter_by(full_name=approver_name).first()
                    if user:
                        booking_dict['approved_by'] = user.id
        
        # Include payments
        if hasattr(booking, 'payments'):
            booking_dict['payments'] = [p.to_dict() for p in booking.payments]
        
        return jsonify(booking_dict), 200
    except Exception as e:
        print(f"Error getting booking: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/bookings/<int:booking_id>/payment', methods=['PUT'])
@login_required
@require_permission('bookings', 'update')
def process_booking_payment(booking_id):
    """
    Process a payment for a booking.
    Handles commitment deposits, balance payments, and full payments.
    """
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        booking = TourBooking.query.get_or_404(booking_id)
        data = request.json
        
        # Validate required fields
        payment_type = data.get('payment_type')
        amount = data.get('amount')
        payment_method = data.get('payment_method', 'manual')
        reference_number = data.get('reference_number')
        notes = data.get('notes')
        
        if not payment_type or not amount:
            return jsonify({'error': 'Payment type and amount are required'}), 400
        
        # Validate payment type
        valid_types = ['commitment', 'balance', 'full']
        if payment_type not in valid_types:
            return jsonify({'error': 'Invalid payment type'}), 400
        
        # Check if booking is in a valid state for payments
        if booking.status in ['rejected', 'cancelled']:
            return jsonify({'error': f'Cannot process payment for a {booking.status} booking'}), 400
        
        # Check if booking is already fully paid
        if booking.payment_status == 'fully_paid':
            return jsonify({'error': 'This booking is already fully paid'}), 400
        
        # Calculate commitment percentage
        commitment_percentage = 30.0
        if booking.package and hasattr(booking.package, 'commitment_percentage'):
            commitment_percentage = booking.package.commitment_percentage or 30.0
        
        commitment_amount = booking.total_amount * (commitment_percentage / 100)
        
        # Store previous status for email
        old_status = booking.status
        old_payment_status = booking.payment_status
        
        # Validate amount based on payment type
        if payment_type == 'commitment':
            if booking.commitment_paid:
                return jsonify({'error': 'Commitment deposit has already been paid'}), 400
            
            if amount < commitment_amount * 0.5:
                return jsonify({
                    'error': f'Commitment deposit should be at least KES {commitment_amount:,.0f}'
                }), 400
            
            if amount > commitment_amount * 1.5:
                if not data.get('confirmed_overpayment'):
                    return jsonify({
                        'warning': f'Amount exceeds commitment deposit by KES {amount - commitment_amount:,.0f}',
                        'commitment_amount': commitment_amount,
                        'requested_amount': amount
                    }), 409
            
            booking.commitment_paid = True
            booking.commitment_paid_date = datetime.utcnow()
            booking.commitment_amount = amount
            booking.payment_status = 'commitment_paid'
            
            if booking.status == 'confirmed':
                booking.status = 'commitment_pending'
            
        elif payment_type == 'balance' or payment_type == 'full':
            if payment_type == 'balance' and not booking.commitment_paid:
                return jsonify({'error': 'Commitment deposit must be paid first'}), 400
            
            remaining = booking.total_amount - (booking.commitment_amount if booking.commitment_paid else 0)
            
            if amount > remaining:
                return jsonify({'error': f'Amount exceeds remaining balance of KES {remaining:,.0f}'}), 400
            
            if payment_type == 'full' or amount >= remaining:
                booking.full_payment_date = datetime.utcnow()
                booking.payment_status = 'fully_paid'
                booking.status = 'cleared'
            else:
                booking.payment_status = 'partially_paid'
        
        # Create payment record
        from models import TourPayment
        
        payment = TourPayment(
            booking_id=booking.id,
            amount=amount,
            payment_type=payment_type,
            payment_method=payment_method,
            reference_number=reference_number,
            verification_notes=notes,
            verified_by_id=current_user.id,
            verification_date=datetime.utcnow(),
            status='verified'
        )
        
        db.session.add(payment)
        booking.updated_at = datetime.utcnow()
        db.session.commit()
        
        #   Send email notification based on payment type
        try:
            from services.tour_email_service import TourEmailService
            email_service = TourEmailService()
            
            if payment_type == 'commitment':
                email_service.send_payment_received(booking, amount, 'commitment')
                print(f"  Commitment payment email sent for booking {booking.reference}")
            elif payment_type == 'balance':
                email_service.send_payment_received(booking, amount, 'balance')
                print(f"  Balance payment email sent for booking {booking.reference}")
            elif payment_type == 'full':
                email_service.send_payment_received(booking, amount, 'full')
                print(f"  Full payment email sent for booking {booking.reference}")
                
            # If booking status changed to 'cleared', send confirmation
            if booking.status == 'cleared' and old_status != 'cleared':
                email_service.send_booking_cleared(booking)
                print(f"  Clearance confirmation email sent for booking {booking.reference}")
                
        except Exception as e:
            print(f"  Failed to send payment email: {e}")
        
        # Log activity
        log_activity(
            user=current_user,
            action='payment_processed',
            resource_type='booking',
            resource_id=booking.id,
            description=f'Processed {payment_type} payment of KES {amount:,.0f} for booking {booking.reference}'
        )
        
        return jsonify({
            'success': True,
            'message': f'Payment of KES {amount:,.0f} processed successfully',
            'booking': booking.to_dict(include_package=True),
            'payment': payment.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error processing payment: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500





@admin_bp.route('/tour/bookings/<int:booking_id>/status', methods=['PUT'])
@login_required
def update_booking_status(booking_id):
    """Update booking status with approval tracking"""
    try:
        booking = TourBooking.query.get_or_404(booking_id)
        data = request.get_json()
        new_status = data.get('status')
        notes = data.get('notes')
        
        valid_statuses = ['pending', 'confirmed', 'rejected', 'completed', 'cancelled', 'commitment_pending', 'cleared']
        if new_status not in valid_statuses:
            return jsonify({'error': 'Invalid status'}), 400
        
        old_status = booking.status
        booking.status = new_status
        
        #   Track approval - ALWAYS set approved_by when status changes to confirmed or rejected
        if new_status in ['confirmed', 'rejected']:
            booking.approved_by = current_user.id
            booking.approved_at = datetime.utcnow()
            
            # Only set the note if it's a new approval
            if new_status == 'confirmed' and old_status != 'confirmed':
                booking.notes = f"Approved by {current_user.full_name} on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n{notes or ''}"
            elif new_status == 'rejected':
                booking.notes = f"Rejected by {current_user.full_name} on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n{notes or ''}"
        
        # If notes are provided, append or replace
        if notes and new_status not in ['confirmed', 'rejected']:
            booking.notes = notes
        
        booking.updated_at = datetime.utcnow()
        db.session.commit()
        
        #   Get the updated booking with approver info
        booking_dict = booking.to_dict(include_package=True)
        
        #   Ensure approved_by fields are properly set
        booking_dict['approved_by'] = booking.approved_by
        booking_dict['approved_by_name'] = booking.approved_by_user.full_name if booking.approved_by_user else None
        booking_dict['approved_at'] = booking.approved_at.isoformat() if booking.approved_at else None
        
        return jsonify({
            'success': True,
            'message': f'Booking {new_status} successfully',
            'booking': booking_dict
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"Error updating booking status: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/tour/packages', methods=['GET'])
@login_required
def get_tour_packages():
    """Get all tour packages"""
    try:
        # Check if user has access
        if not user_has_component('tour-packages'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get all active packages
        packages = TourPackage.query.filter_by(is_active=True).all()
        
    
        
        # Return as dictionary
        return jsonify({
            'packages': [p.to_dict() for p in packages]
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/tour/packages', methods=['POST'])
@login_required
@require_permission('tour-packages', 'create')
def create_tour_package():
    """Create a tour package"""
    try:
        if not user_has_component('tour-packages'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        required_fields = ['name', 'slug', 'description', 'base_price']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        package = TourPackage(
            name=data['name'],
            slug=data['slug'],
            description=data['description'],
            short_description=data.get('short_description'),
            base_price=data['base_price'],
            min_people=data.get('min_people', 1),
            max_people=data.get('max_people', 300),
            commitment_percentage=data.get('commitment_percentage', 30.0),
            discount_tiers=data.get('discount_tiers', {
                '1-50': 0.05,
                '51-100': 0.10,
                '101-150': 0.15,
                '151-200': 0.20,
                '201+': 0.25
            }),
            duration_hours=data.get('duration_hours', 2),
            includes=data.get('includes', []),
            excludes=data.get('excludes', []),
            image_url=data.get('image_url'),
            gallery_images=data.get('gallery_images', []),
            is_active=data.get('is_active', True),
            is_featured=data.get('is_featured', False),
            created_by_id=current_user.id
        )
        
        db.session.add(package)
        db.session.commit()
        return jsonify({'message': 'Package created', 'package': package.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/tour/packages/<int:id>', methods=['PUT'])
@login_required
@require_permission('tour-packages', 'update')
def update_tour_package(id):
    """Update a tour package"""
    try:
        if not user_has_component('tour-packages'):
            return jsonify({'error': 'Access denied'}), 403
        
        package = TourPackage.query.get_or_404(id)
        data = request.json
        
        updatable_fields = ['name', 'slug', 'description', 'short_description', 'base_price',
                           'min_people', 'max_people', 'commitment_percentage', 'discount_tiers',
                           'duration_hours', 'includes', 'excludes', 'image_url', 'gallery_images',
                           'is_active', 'is_featured']
        
        for field in updatable_fields:
            if field in data:
                setattr(package, field, data[field])
        
        package.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'Package updated', 'package': package.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/tour/packages/<int:id>', methods=['DELETE'])
@login_required
@require_permission('tour-packages', 'delete')
def delete_tour_package(id):
    """Delete a tour package"""
    try:
        if not user_has_component('tour-packages'):
            return jsonify({'error': 'Access denied'}), 403
        
        package = TourPackage.query.get_or_404(id)
        
        if package.bookings.count() > 0:
            return jsonify({'error': 'Cannot delete package with existing bookings'}), 400
        
        db.session.delete(package)
        db.session.commit()
        return jsonify({'message': 'Package deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/tour/reports/summary', methods=['GET'])
@login_required
def get_tour_reports_summary():
    """Get tour reports summary with actual data"""
    try:
        if not user_has_component('tour-reports'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get date parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        #   Handle missing dates with defaults
        if not start_date_str or not end_date_str:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=30)
        else:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d') + timedelta(days=1)
            except ValueError as e:
                return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
        
        #   Ensure we have valid dates
        if start_date > end_date:
            return jsonify({'error': 'Start date must be before end date'}), 400
        
        # Query bookings within date range
        bookings = TourBooking.query.filter(
            TourBooking.created_at >= start_date,
            TourBooking.created_at < end_date
        ).all()
        
        # Calculate statistics from actual data
        total_bookings = len(bookings)
        total_revenue = sum(b.total_amount for b in bookings if b.status in ['completed', 'cleared'])
        total_visitors = sum(b.people_count for b in bookings) if bookings else 0
        
        # Status breakdown
        statuses = {
            'pending': len([b for b in bookings if b.status == 'pending']),
            'confirmed': len([b for b in bookings if b.status == 'confirmed']),
            'completed': len([b for b in bookings if b.status == 'completed']),
            'cancelled': len([b for b in bookings if b.status == 'cancelled']),
            'rejected': len([b for b in bookings if b.status == 'rejected']),
            'commitment_pending': len([b for b in bookings if b.status == 'commitment_pending']),
            'cleared': len([b for b in bookings if b.status == 'cleared']),
        }
        
        # Package popularity
        package_counts = {}
        package_revenue = {}
        for b in bookings:
            if b.package_id:
                package_counts[b.package_id] = package_counts.get(b.package_id, 0) + 1
                if b.status in ['completed', 'cleared']:
                    package_revenue[b.package_id] = package_revenue.get(b.package_id, 0) + b.total_amount
        
        popular_packages = []
        for pkg_id, count in sorted(package_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            pkg = TourPackage.query.get(pkg_id)
            if pkg:
                popular_packages.append({
                    'id': pkg.id,
                    'name': pkg.name,
                    'total_bookings': count,
                    'percentage': round((count / total_bookings * 100), 1) if total_bookings > 0 else 0,
                    'revenue': package_revenue.get(pkg_id, 0)
                })
        
        # Daily booking data for charts
        daily_data = {}
        for b in bookings:
            date_key = b.created_at.strftime('%Y-%m-%d')
            if date_key not in daily_data:
                daily_data[date_key] = {'bookings': 0, 'revenue': 0}
            daily_data[date_key]['bookings'] += 1
            if b.status in ['completed', 'cleared']:
                daily_data[date_key]['revenue'] += b.total_amount
        
        # Sort daily data
        sorted_dates = sorted(daily_data.keys())
        daily_bookings = [daily_data[d]['bookings'] for d in sorted_dates]
        daily_revenue = [daily_data[d]['revenue'] for d in sorted_dates]
        
        # Conversion rate
        conversion_rate = round((statuses['completed'] / total_bookings * 100), 1) if total_bookings > 0 else 0
        
        # Recent activity (last 10 bookings)
        recent_activity = []
        for b in bookings[:10]:
            recent_activity.append({
                'id': b.id,
                'type': b.status,
                'message': f'{b.status.title()} booking - {b.customer_name}',
                'created_at': b.created_at.isoformat() if b.created_at else None
            })
        
        return jsonify({
            'total_bookings': total_bookings,
            'total_revenue': total_revenue,
            'total_visitors': total_visitors,
            'conversion_rate': conversion_rate,
            'pending': statuses['pending'],
            'confirmed': statuses['confirmed'],
            'completed': statuses['completed'],
            'cancelled': statuses['cancelled'],
            'rejected': statuses['rejected'],
            'commitment_pending': statuses['commitment_pending'],
            'cleared': statuses['cleared'],
            'popular_packages': popular_packages,
            'recent_activity': recent_activity,
            'daily_bookings': daily_bookings,
            'daily_dates': sorted_dates,
            'daily_revenue': daily_revenue,
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/reports/export', methods=['GET'])
@login_required
def export_tour_report():
    """Export tour report in CSV or PDF format"""
    try:
        format_type = request.args.get('format', 'csv')
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'error': 'Start date and end date are required'}), 400
        
        from datetime import datetime, timedelta
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d') + timedelta(days=1)
        
        # Get bookings in date range
        bookings = TourBooking.query.filter(
            TourBooking.created_at >= start_date,
            TourBooking.created_at < end_date
        ).all()
        
        if format_type == 'csv':
            import csv
            from io import StringIO
            
            output = StringIO()
            writer = csv.writer(output)
            
            # Headers
            writer.writerow([
                'Reference', 'Customer Name', 'Customer Email', 'Customer Phone',
                'Package', 'Tour Date', 'People Count', 'Total Amount',
                'Status', 'Payment Status', 'Created At', 'Approved By'
            ])
            
            # Data
            for b in bookings:
                # Get approver name
                approver_name = b.approved_by_user.full_name if b.approved_by_user else None
                if not approver_name and b.notes:
                    import re
                    match = re.search(r'Approved by ([^\n]+)', b.notes)
                    if match:
                        approver_name = match.group(1).strip()
                
                writer.writerow([
                    b.reference,
                    b.customer_name,
                    b.customer_email,
                    b.customer_phone,
                    b.package.name if b.package else 'N/A',
                    b.tour_date.strftime('%Y-%m-%d %H:%M') if b.tour_date else 'N/A',
                    b.people_count,
                    f"{b.total_amount:.2f}",
                    b.status,
                    b.payment_status,
                    b.created_at.strftime('%Y-%m-%d %H:%M') if b.created_at else 'N/A',
                    approver_name or 'N/A'
                ])
            
            csv_content = output.getvalue()
            output.close()
            
            return jsonify({
                'csv_content': csv_content,
                'filename': f'report_{start_date_str}_to_{end_date_str}.csv'
            }), 200
            
        elif format_type == 'pdf':
            # Check if ReportLab is available
            try:
                from reportlab.lib import colors
                from reportlab.lib.pagesizes import landscape, A4
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
                from reportlab.lib.units import inch, cm
                from reportlab.pdfbase import pdfmetrics
                from reportlab.pdfbase.ttfonts import TTFont
                import os
            except ImportError:
                return jsonify({'error': 'PDF generation not available. Please install reportlab.'}), 500
            
            try:
                import os
                # Create filename
                filename = f"revenue_report_{start_date_str}_{end_date_str}.pdf"
                filepath = os.path.join('static', 'reports', filename)
                
                # Ensure directory exists
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                
                doc = SimpleDocTemplate(
                    filepath,
                    pagesize=landscape(A4),
                    rightMargin=72,
                    leftMargin=72,
                    topMargin=72,
                    bottomMargin=72
                )
                story = []
                
                # ============================================================
                # PAGE 1: HEADER + SUMMARY STATISTICS
                # ============================================================
                
                # Try to add logo if it exists
                logo_path = os.path.join('static', 'images', 'logo.png')
                logo_path_alt = os.path.join('static', 'logo.png')
                
                logo_exists = os.path.exists(logo_path) or os.path.exists(logo_path_alt)
                logo_file = logo_path if os.path.exists(logo_path) else logo_path_alt if os.path.exists(logo_path_alt) else None
                
                if logo_exists and logo_file:
                    try:
                        logo = Image(logo_file, width=1.5*inch, height=1.0*inch)
                        logo.hAlign = 'CENTER'
                        
                        title_style = ParagraphStyle(
                            'Title',
                            parent=getSampleStyleSheet()['Heading1'],
                            fontSize=24,
                            textColor=colors.HexColor('#1e3a8a'),
                            alignment=TA_CENTER,
                            spaceAfter=5,
                            fontName='Helvetica-Bold'
                        )
                        
                        header_table_data = [
                            
                            [ Paragraph("MERU DAIRY TOURS", title_style)]
                        ]
                        
                        header_table = Table(header_table_data, colWidths=[2*inch, 5*inch])
                        header_table.setStyle(TableStyle([
                            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                            ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
                        ]))
                        story.append(header_table)
                    except:
                        title_style = ParagraphStyle(
                            'Title',
                            parent=getSampleStyleSheet()['Heading1'],
                            fontSize=24,
                            textColor=colors.HexColor('#1e3a8a'),
                            alignment=TA_CENTER,
                            spaceAfter=5,
                            fontName='Helvetica-Bold'
                        )
                        story.append(Paragraph("MERU DAIRY TOURS", title_style))
                else:
                    title_style = ParagraphStyle(
                        'Title',
                        parent=getSampleStyleSheet()['Heading1'],
                        fontSize=24,
                        textColor=colors.HexColor('#1e3a8a'),
                        alignment=TA_CENTER,
                        spaceAfter=5,
                        fontName='Helvetica-Bold'
                    )
                    story.append(Paragraph("MERU DAIRY TOURS", title_style))
                
                # Subtitle - Revenue Report
                subtitle_style = ParagraphStyle(
                    'Subtitle',
                    parent=getSampleStyleSheet()['Normal'],
                    fontSize=14,
                    textColor=colors.HexColor('#475569'),
                    alignment=TA_CENTER,
                    spaceAfter=5
                )
                story.append(Paragraph("Revenue Report", subtitle_style))
                
                # Date range - centered
                date_style = ParagraphStyle(
                    'DateRange',
                    parent=getSampleStyleSheet()['Normal'],
                    fontSize=12,
                    textColor=colors.HexColor('#64748b'),
                    alignment=TA_CENTER,
                    spaceAfter=20
                )
                date_range = f"{start_date.strftime('%B %d, %Y')} - {(end_date - timedelta(days=1)).strftime('%B %d, %Y')}"
                story.append(Paragraph(date_range, date_style))
                
                # Line separator
                story.append(Spacer(1, 10))
                
                # ============================================================
                # SUMMARY STATISTICS
                # ============================================================
                
                total_bookings = len(bookings)
                
                # REVENUE: Use CLEARED bookings
                cleared_bookings = [b for b in bookings if b.status == 'cleared']
                total_revenue = sum(b.total_amount for b in cleared_bookings) if cleared_bookings else 0
                
                confirmed_bookings = [b for b in bookings if b.status == 'confirmed']
                confirmed_revenue = sum(b.total_amount for b in confirmed_bookings) if confirmed_bookings else 0
                
                commitment_pending_bookings = [b for b in bookings if b.status == 'commitment_pending']
                commitment_pending_revenue = sum(b.total_amount for b in commitment_pending_bookings) if commitment_pending_bookings else 0
                
                # Counts by status
                pending_count = len([b for b in bookings if b.status == 'pending'])
                confirmed_count = len(confirmed_bookings)
                commitment_pending_count = len(commitment_pending_bookings)
                cleared_count = len(cleared_bookings)
                cancelled_count = len([b for b in bookings if b.status == 'cancelled'])
                rejected_count = len([b for b in bookings if b.status == 'rejected'])
                completed_count = len([b for b in bookings if b.status == 'completed'])
                
                # Summary title - centered
                summary_title_style = ParagraphStyle(
                    'SummaryTitle',
                    parent=getSampleStyleSheet()['Heading2'],
                    fontSize=14,
                    textColor=colors.HexColor('#1e3a8a'),
                    alignment=TA_CENTER,
                    spaceAfter=10,
                    fontName='Helvetica-Bold'
                )
                story.append(Paragraph("SUMMARY STATISTICS", summary_title_style))
                
                # Summary data
                summary_data = [
                    ['Metric', 'Value'],
                    ['Total Bookings', str(total_bookings)],
                    ['Total Revenue (Cleared)', f"KES {total_revenue:,.2f}"],
                    ['Confirmed Bookings', str(confirmed_count)],
                    ['Commitment Pending', str(commitment_pending_count)],
                    ['Pending Bookings', str(pending_count)],
                    ['Cleared Bookings', str(cleared_count)],
                    ['Completed Bookings', str(completed_count)],
                    ['Cancelled Bookings', str(cancelled_count)],
                    ['Rejected Bookings', str(rejected_count)],
                ]
                
                summary_table = Table(summary_data, colWidths=[3*inch, 3*inch])
                summary_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#d1d5db')),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                ]))
                
                # Center the summary table
                summary_table.hAlign = 'CENTER'
                story.append(summary_table)
                story.append(Spacer(1, 20))
                
                # ============================================================
                # PAGE BREAK - Booking Details start on new page
                # ============================================================
                
                story.append(PageBreak())
                
                # ============================================================
                # PAGE 2: BOOKING DETAILS TABLE
                # ============================================================
                
                table_title_style = ParagraphStyle(
                    'TableTitle',
                    parent=getSampleStyleSheet()['Heading2'],
                    fontSize=14,
                    textColor=colors.HexColor('#1e3a8a'),
                    alignment=TA_CENTER,
                    spaceAfter=10,
                    fontName='Helvetica-Bold'
                )
                story.append(Paragraph("BOOKING DETAILS", table_title_style))
                
                # Headers
                table_data = [
                    ['Ref', 'Customer', 'Package', 'Date', 'People', 'Amount (KES)', 'Status', 'Payment']
                ]
                
                # Add booking data (limit to 20 for PDF readability)
                for b in bookings[:20]:
                    # Get status display
                    status_display = b.status.replace('_', ' ').title()
                    
                    # Get payment status display
                    payment_display = b.payment_status.replace('_', ' ').title() if b.payment_status else 'N/A'
                    
                    table_data.append([
                        b.reference,
                        b.customer_name[:25] + '...' if len(b.customer_name) > 25 else b.customer_name,
                        b.package.name[:20] + '...' if b.package and len(b.package.name) > 20 else (b.package.name if b.package else 'N/A'),
                        b.tour_date.strftime('%d %b %Y') if b.tour_date else 'N/A',
                        str(b.people_count),
                        f"{b.total_amount:,.2f}",
                        status_display,
                        payment_display
                    ])
                
                # Add note if there are more bookings
                if len(bookings) > 20:
                    table_data.append([
                        '...', f'And {len(bookings) - 20} more bookings', '', '', '', '', '', ''
                    ])
                
                # Create table with proper column widths
                col_widths = [1*inch, 1.5*inch, 1.3*inch, 1*inch, 0.6*inch, 1.2*inch, 1*inch, 1*inch]
                table = Table(table_data, colWidths=col_widths, repeatRows=1)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f59e0b')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#d1d5db')),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                # Center the table
                table.hAlign = 'CENTER'
                story.append(table)
                
                # ============================================================
                # TOTAL REVENUE FOOTER
                # ============================================================
                
                story.append(Spacer(1, 10))
                
                total_row_style = ParagraphStyle(
                    'TotalRow',
                    parent=getSampleStyleSheet()['Normal'],
                    fontSize=12,
                    textColor=colors.HexColor('#1e3a8a'),
                    alignment=TA_RIGHT,
                    fontName='Helvetica-Bold'
                )
                
                total_text = f"<b>Total Revenue (All Bookings): KES {sum(b.total_amount for b in bookings):,.2f}</b>"
                story.append(Paragraph(total_text, total_row_style))
                
                # ============================================================
                # FOOTER
                # ============================================================
                
                story.append(Spacer(1, 20))
                
                footer_style = ParagraphStyle(
                    'Footer',
                    parent=getSampleStyleSheet()['Normal'],
                    fontSize=10,
                    textColor=colors.HexColor('#94a3b8'),
                    alignment=TA_CENTER,
                    spaceAfter=5
                )
                
                story.append(Paragraph(f"Report Generated: {datetime.utcnow().strftime('%B %d, %Y at %H:%M')}", footer_style))
                story.append(Paragraph("Meru Central Dairy Co-operative Union Ltd", footer_style))
                story.append(Paragraph("P.O. Box 2919, Meru-Kenya | Tel: 0710 901376", footer_style))
                
                # Build the PDF
                doc.build(story)
                
                return send_file(
                    filepath,
                    as_attachment=True,
                    download_name=filename,
                    mimetype='application/pdf'
                )
                
            except Exception as e:
                print(f"  PDF generation error: {e}")
                import traceback
                traceback.print_exc()
                # Fallback to CSV
                import csv
                from io import StringIO
                output = StringIO()
                writer = csv.writer(output)
                writer.writerow([
                    'Reference', 'Customer Name', 'Email', 'Phone',
                    'Package', 'Tour Date', 'People', 'Amount', 'Status', 'Payment Status'
                ])
                for b in bookings:
                    writer.writerow([
                        b.reference,
                        b.customer_name,
                        b.customer_email,
                        b.customer_phone,
                        b.package.name if b.package else 'N/A',
                        b.tour_date.strftime('%Y-%m-%d') if b.tour_date else 'N/A',
                        b.people_count,
                        f"{b.total_amount:.2f}",
                        b.status,
                        b.payment_status
                    ])
                csv_content = output.getvalue()
                output.close()
                return jsonify({
                    'csv_content': csv_content,
                    'filename': f'report_{start_date_str}_to_{end_date_str}.csv'
                }), 200
        
        return jsonify({'error': 'Invalid format'}), 400
        
    except Exception as e:
        print(f"  Report export error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500









@admin_bp.route('/tour/dashboard/booking-trend', methods=['GET'])
@login_required
def get_booking_trend():
    """Get booking trend data for charts"""
    try:
        days = request.args.get('days', 7, type=int)
        
        from datetime import timedelta
        labels = []
        data = []
        
        for i in range(days - 1, -1, -1):
            date = datetime.utcnow() - timedelta(days=i)
            date_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            date_end = date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            count = TourBooking.query.filter(
                TourBooking.created_at >= date_start,
                TourBooking.created_at <= date_end
            ).count()
            
            labels.append(date.strftime('%a'))
            data.append(count)
        
        return jsonify({
            'labels': labels,
            'data': data
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/dashboard/revenue-trend', methods=['GET'])
@login_required
def get_revenue_trend():
    """Get revenue trend data for charts using same logic as tour reports"""
    try:
        days = request.args.get('days', 7, type=int)
        
        from datetime import datetime, timedelta
        labels = []
        data = []
        
        for i in range(days - 1, -1, -1):
            date = datetime.utcnow() - timedelta(days=i)
            date_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            date_end = date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            #   Get completed bookings for revenue (same as tour reports)
            bookings = TourBooking.query.filter(
                TourBooking.status == 'completed',
                TourBooking.created_at >= date_start,
                TourBooking.created_at <= date_end
            ).all()
            
            #   Calculate revenue the same way
            total = sum(b.total_amount for b in bookings) if bookings else 0
            
            labels.append(date.strftime('%a'))
            data.append(float(total))  # Ensure it's a number
        
        return jsonify({
            'labels': labels,
            'data': data
        }), 200
    except Exception as e:
        print(f"  Error in get_revenue_trend: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
 
# PARTNERS & REFERRALS 

@admin_bp.route('/partners', methods=['GET'])
@login_required
def get_partners():
    """Get all partners"""
    try:
        if not user_has_component('partners'):
            return jsonify({'error': 'Access denied'}), 403
        
        partners = User.query.filter_by(role='partner').all()
        return jsonify([{
            'id': p.id,
            'email': p.email,
            'full_name': p.full_name,
            'referral_code': p.referral_code,
            'total_clicks': p.total_clicks,
            'total_conversions': p.total_conversions,
            'is_active': p.is_active,
            'created_at': p.created_at.isoformat() if p.created_at else None
        } for p in partners]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/partners/<int:id>', methods=['PUT'])
@login_required
@require_permission('partners', 'update')
def update_partner(id):
    """Update a partner"""
    try:
        if not user_has_component('partners'):
            return jsonify({'error': 'Access denied'}), 403
        
        partner = User.query.get_or_404(id)
        data = request.json
        
        if 'full_name' in data:
            partner.full_name = data['full_name']
        if 'is_active' in data:
            partner.is_active = data['is_active']
        
        partner.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'Partner updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/partners/links', methods=['GET'])
@login_required
def get_partner_links():
    """Get all referral links"""
    try:
        #  Check component permission
        # if not user_has_component('partner-links'):
        #     return jsonify({'error': 'Access denied'}), 403
        
        #  For partners, only show their own links
        if current_user.role == 'partner':
            links = ReferralLink.query.filter_by(user_id=current_user.id).order_by(ReferralLink.created_at.desc()).all()
        else:
          
            links = ReferralLink.query.order_by(ReferralLink.created_at.desc()).all()
        
        return jsonify([l.to_dict() for l in links]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/partners/links', methods=['POST'])
@login_required
def create_partner_link():
    """Create a referral link"""
    try:
        #  Check component permission
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        # Validate required fields
        if not data.get('name'):
            return jsonify({'error': 'Link name is required'}), 400
        
        link = ReferralLink(
            user_id=current_user.id,
            name=data['name'],
            destination_url=data.get('destination_url'),
            campaign_name=data.get('campaign_name'),
            is_active=data.get('is_active', True)
        )
        link.generate_code()
        db.session.add(link)
        db.session.commit()
        
        # Log activity
        log_activity(
            user=current_user,
            action='create',
            resource_type='referral_link',
            resource_id=link.id,
            description=f'Created referral link: {link.name}'
        )
        
        return jsonify({
            'message': 'Link created successfully',
            'link': link.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/partners/links/<int:link_id>', methods=['PUT'])
@login_required
def update_partner_link(link_id):
    """Update a referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        
        #   Check ownership - users can only edit their own links
        if link.user_id != current_user.id and current_user.role not in ['admin', 'super_admin']:
            return jsonify({'error': 'You can only edit your own links'}), 403
        
        data = request.json
        if 'name' in data:
            link.name = data['name']
        if 'destination_url' in data:
            link.destination_url = data['destination_url']
        if 'campaign_name' in data:
            link.campaign_name = data['campaign_name']
        if 'is_active' in data:
            link.is_active = data['is_active']
        
        db.session.commit()
        return jsonify({
            'message': 'Link updated successfully',
            'link': link.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/partners/links/<int:link_id>/toggle', methods=['PUT'])
@login_required
def toggle_partner_link(link_id):
    """Toggle link active status"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        
        #   Check ownership
        if link.user_id != current_user.id and current_user.role not in ['admin', 'super_admin']:
            return jsonify({'error': 'You can only modify your own links'}), 403
        
        link.is_active = not link.is_active
        db.session.commit()
        
        return jsonify({
            'message': f"Link {'activated' if link.is_active else 'deactivated'}",
            'link': link.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/partners/links/<int:link_id>', methods=['DELETE'])
@login_required
def delete_partner_link(link_id):
    """Delete a referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        
        #   Check ownership
        if link.user_id != current_user.id and current_user.role not in ['admin', 'super_admin']:
            return jsonify({'error': 'You can only delete your own links'}), 403
        
        db.session.delete(link)
        db.session.commit()
        
        return jsonify({
            'message': 'Link deleted successfully'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/partners/analytics', methods=['GET'])
@login_required
def get_partner_analytics():
    """Get referral analytics"""
    try:
        if not user_has_component('partner-analytics'):
            return jsonify({'error': 'Access denied'}), 403
        
        total_links = ReferralLink.query.count()
        total_clicks = db.session.query(db.func.sum(ReferralLink.total_clicks)).scalar() or 0
        total_conversions = db.session.query(db.func.sum(ReferralLink.conversions)).scalar() or 0
        
        return jsonify({
            'total_links': total_links,
            'total_clicks': total_clicks,
            'total_conversions': total_conversions,
            'conversion_rate': round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
 
# PROFILE 

@admin_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """Get current user profile"""
    try:
        if not user_has_component('profile'):
            return jsonify({'error': 'Access denied'}), 403
        
        return jsonify(current_user.to_dict()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """Update current user profile"""
    try:
        if not user_has_component('profile'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        full_name = data.get('full_name')
        
        if full_name:
            current_user.full_name = full_name
            db.session.commit()
        
        return jsonify({'message': 'Profile updated', 'user': current_user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    """Change current user password"""
    try:
        if not user_has_component('profile'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not current_user.check_password(current_password):
            return jsonify({'error': 'Current password is incorrect'}), 401
        
        from auth_routes import validate_password
        valid, message = validate_password(new_password)
        if not valid:
            return jsonify({'error': message}), 400
        
        current_user.set_password(new_password)
        db.session.commit()
        return jsonify({'message': 'Password changed successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
 
# USERS 

@admin_bp.route('/users', methods=['GET'])
@login_required
def get_users():
    """Get all users"""
    try:
        if not user_has_component('users'):
            return jsonify({'error': 'Access denied'}), 403
        
        users = User.query.order_by(User.created_at.desc()).all()
        return jsonify([{
            'id': u.id,
            'email': u.email,
            'full_name': u.full_name,
            'role': u.role,
            'role_id': u.role_id,
            'is_active': u.is_active,
            'is_approved': u.is_approved,
            'email_verified': u.email_verified,
            'referral_code': u.referral_code,
            'total_clicks': u.total_clicks,
            'total_conversions': u.total_conversions,
            'created_at': u.created_at.isoformat() if u.created_at else None,
            'last_login': u.last_login.isoformat() if u.last_login else None
        } for u in users]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/users', methods=['POST'])
@login_required
@require_permission('users', 'create')
def create_user():
    """Create a new user"""
    try:
        if not user_has_component('users'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        email = data.get('email', '').lower().strip()
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'User already exists'}), 400
        
        role_name = data.get('role', 'partner')
        role_id = data.get('role_id')
        
        if role_id:
            role = Role.query.get(role_id)
            if role:
                role_name = role.name
        
        temp_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
        
        user = User(
            email=email,
            full_name=data.get('full_name', '').strip(),
            role=role_name,
            role_id=role_id,
            is_active=data.get('is_active', True),
            is_approved=data.get('is_approved', True),
            email_verified=True,
            created_by_id=current_user.id
        )
        user.set_password(temp_password)
        db.session.add(user)
        db.session.commit()
        
        try:
            log_activity(
                user=current_user,  
                action='create',
                resource_type='user',
                resource_id=user.id,
                description=f'Created user: {user.email}'
            )
        except Exception as log_error:
            print(f"  Failed to log activity: {log_error}")
            
        
        return jsonify({
            'message': 'User created',
            'user': user.to_dict(),
            'temporary_password': temp_password
        }), 201
    except Exception as e:
        db.session.rollback()
        print(f"  Error creating user: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<int:id>', methods=['PUT'])
@login_required
@require_permission('users', 'update')
def update_user(id):
    """Update a user"""
    try:
        if not user_has_component('users'):
            return jsonify({'error': 'Access denied'}), 403
        
        user = User.query.get_or_404(id)
        data = request.json
        
        if 'full_name' in data:
            user.full_name = data['full_name']
        if 'role_id' in data:
            role = Role.query.get(data['role_id'])
            if role:
                user.role = role.name
                user.role_id = role.id
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'is_approved' in data:
            user.is_approved = data['is_approved']
        
        user.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': 'User updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/users/<int:id>', methods=['DELETE'])
@login_required
@require_permission('users', 'delete')
def delete_user(id):
    """
    Permanently delete a user and ALL associated data.
    Handles all foreign key constraints properly.
    """
    try:
        if not user_has_component('users'):
            return jsonify({'error': 'Access denied'}), 403
        
        user = User.query.get_or_404(id)
        
        # Prevent deleting yourself
        if user.id == current_user.id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        # Prevent deleting super_admin if you're not one
        if user.role == 'super_admin' and current_user.role != 'super_admin':
            return jsonify({'error': 'Cannot delete super admin'}), 403
        
        # Store user info for logging
        user_email = user.email
        user_name = user.full_name
        user_id = user.id
        
        print(f" Starting cascade delete for user: {user_email} (ID: {user_id})")
        
        from models import (
            ReferralLink, ReferralClick, ReferralNavigation,
            UserPermission, ResourcePermission,
            ActivityLog, BlogPost, JobApplication,
            TourBooking, TourPayment, TourInvoice, TourAvailability,
            NewsletterSubscriber, ContactMessage,
            LoginAttempt, OTP, PasswordResetToken,
            EmailVerificationToken, TourPackage, Job, Role
        )
        
        try:
            # ============================================================
            # DELETE IN CORRECT ORDER (Children first, then parents)
            # ============================================================
            
            # 1. REFERRAL DATA 
            print("    Deleting referral data...")
            referral_links = ReferralLink.query.filter_by(user_id=user_id).all()
            for link in referral_links:
                # Delete referral clicks
                ReferralClick.query.filter_by(link_id=link.id).delete()
                # Delete referral navigation data
                ReferralNavigation.query.filter_by(link_id=link.id).delete()
            # Delete referral links
            ReferralLink.query.filter_by(user_id=user_id).delete()
            print("       Deleted referral links and clicks")
            
            # 2. PERMISSIONS
            print("    Deleting permissions...")
            # User permissions
            UserPermission.query.filter_by(user_id=user_id).delete()
            UserPermission.query.filter_by(created_by=user_id).delete()
            # Resource permissions
            ResourcePermission.query.filter_by(user_id=user_id).delete()
            ResourcePermission.query.filter_by(created_by=user_id).delete()
            print("       Deleted permissions")
            
            # 3. AUTH DATA
            print("    Deleting auth data...")
            OTP.query.filter_by(user_id=user_id).delete()
            PasswordResetToken.query.filter_by(user_id=user_id).delete()
            EmailVerificationToken.query.filter_by(user_id=user_id).delete()
            LoginAttempt.query.filter_by(user_id=user_id).delete()
            print("       Deleted auth data")
            
            # 4. ACTIVITY LOGS
            print("    Deleting activity logs...")
            ActivityLog.query.filter_by(user_id=user_id).delete()
            print("       Deleted activity logs")
            
            # 5. TOUR DATA
            print("    Deleting tour data...")
            
            # Get all bookings where user is customer
            tour_bookings = TourBooking.query.filter_by(customer_user_id=user_id).all()
            for booking in tour_bookings:
                # Delete tour invoices (they reference booking_id)
                TourInvoice.query.filter_by(booking_id=booking.id).delete()
                # Delete tour payments (they reference booking_id)
                TourPayment.query.filter_by(booking_id=booking.id).delete()
            
            # Delete the bookings
            TourBooking.query.filter_by(customer_user_id=user_id).delete()
            
            # Update bookings created by this user
            TourBooking.query.filter_by(created_by_id=user_id).update({'created_by_id': None})
            
            # Update tour packages created by this user
            TourPackage.query.filter_by(created_by_id=user_id).update({'created_by_id': None})
            
            # Update tour payments verified by this user
            TourPayment.query.filter_by(verified_by_id=user_id).update({'verified_by_id': None})
            
            # Update tour availability (if it has created_by)
            if hasattr(TourAvailability, 'created_by_id'):
                TourAvailability.query.filter_by(created_by_id=user_id).update({'created_by_id': None})
            
            print("       Deleted/updated tour data")
            
            # 6. BLOG POSTS - Update author to NULL
            print("    Updating blog posts...")
            BlogPost.query.filter_by(author_id=user_id).update({'author_id': None})
            print("       Updated blog posts")
            
            # 7. JOBS - Update created_by to NULL
            print("    Updating jobs...")
            Job.query.filter_by(created_by=user_id).update({'created_by': None})
            print("       Updated jobs")
            
            # 8. JOB APPLICATIONS - Update replied_by to NULL
            print("    Updating job applications...")
            JobApplication.query.filter_by(replied_by=user_id).update({'replied_by': None})
            print("       Updated job applications")
            
            # 9. ROLES - Update created_by_id to NULL
            print("    Updating roles...")
            Role.query.filter_by(created_by_id=user_id).update({'created_by_id': None})
            print("       Updated roles")
            
            # 10. NEWSLETTER - Deactivate
            print("    Deactivating newsletter subscriptions...")
            NewsletterSubscriber.query.filter_by(email=user_email).update({'is_active': False})
            print("       Deactivated newsletter subscriptions")
            
            # 11. CONTACT MESSAGES
            print("    Updating contact messages...")
            ContactMessage.query.filter_by(email=user_email).update({'status': 'archived'})
            print("       Updated contact messages")
            
            # 12.   COMMIT all changes before deleting the user
            db.session.commit()
            print("    All related data deleted/updated")
            
            # ============================================================
            # FINALLY DELETE THE USER
            # ============================================================
            print(f"  🗑️ Deleting user: {user_email}")
            
            # Check if user has any remaining references
            
            db.session.delete(user)
            db.session.commit()
            print(f"    User {user_email} permanently deleted")
            
            # Log the deletion
            log_activity(
                user=current_user,
                action='delete_permanent',
                resource_type='user',
                resource_id=user_id,
                description=f'Permanently deleted user: {user_email} ({user_name}) with all related data'
            )
            
            return jsonify({
                'message': f'User {user_email} and all related data have been permanently deleted',
                'success': True,
                'deleted_user': {
                    'id': user_id,
                    'email': user_email,
                    'name': user_name
                }
            }), 200
            
        except Exception as e:
            db.session.rollback()
            print(f"  Error during cascade delete: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Failed to delete user: {str(e)}'}), 500
            
    except Exception as e:
        db.session.rollback()
        print(f"  Error deleting user {id}: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<int:id>/relations', methods=['GET'])
@login_required
def get_user_relations(id):
    """Debug: See all relations for a user"""
    try:
        user = User.query.get_or_404(id)
        
        from models import (
            ReferralLink, ReferralClick, UserPermission, 
            ResourcePermission, ActivityLog, BlogPost, 
            JobApplication, TourBooking, TourPayment,
            TourInvoice, OTP, PasswordResetToken,
            EmailVerificationToken, LoginAttempt
        )
        
        relations = {
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'role': user.role,
                'is_active': user.is_active
            },
            'counts': {
                'referral_links': ReferralLink.query.filter_by(user_id=user.id).count(),
                'referral_clicks': ReferralClick.query.join(ReferralLink).filter(ReferralLink.user_id == user.id).count(),
                'user_permissions': UserPermission.query.filter_by(user_id=user.id).count(),
                'resource_permissions': ResourcePermission.query.filter_by(user_id=user.id).count(),
                'activity_logs': ActivityLog.query.filter_by(user_id=user.id).count(),
                'blog_posts_author': BlogPost.query.filter_by(author_id=user.id).count(),
                'job_applications_replied': JobApplication.query.filter_by(replied_by=user.id).count(),
                'tour_bookings_customer': TourBooking.query.filter_by(customer_user_id=user.id).count(),
                'tour_payments_verified': TourPayment.query.filter_by(verified_by_id=user.id).count(),
                'tour_invoices': TourInvoice.query.join(TourBooking).filter(TourBooking.customer_user_id == user.id).count(),
                'otp_codes': OTP.query.filter_by(user_id=user.id).count(),
                'password_reset_tokens': PasswordResetToken.query.filter_by(user_id=user.id).count(),
                'email_verification_tokens': EmailVerificationToken.query.filter_by(user_id=user.id).count(),
                'login_attempts': LoginAttempt.query.filter_by(user_id=user.id).count()
            }
        }
        
        return jsonify(relations), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
 
# tour staff 

@admin_bp.route('/tour/staff', methods=['GET'])
@login_required
def get_tour_staff():
    """
    Get tour staff members only.
    Accessible to: super_admin, admin, tour_manager, tour_assistant
    """
    try:
        # Check if user has access to tour-staff component
        if not user_has_component('tour-staff'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get query parameters for pagination
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '')
        status = request.args.get('status', 'all')
        
        # Build query - only tour staff roles
        query = User.query.filter(
            User.role.in_(['tour_manager', 'tour_assistant'])
        )
        
        # Apply search filter
        if search:
            query = query.filter(
                db.or_(
                    User.full_name.ilike(f'%{search}%'),
                    User.email.ilike(f'%{search}%')
                )
            )
        
        # Apply status filter
        if status == 'active':
            query = query.filter_by(is_active=True)
        elif status == 'inactive':
            query = query.filter_by(is_active=False)
        
        # Order by created_at desc
        query = query.order_by(User.created_at.desc())
        
        # Paginate
        paginated = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Format response
        staff_data = [{
            'id': u.id,
            'email': u.email,
            'full_name': u.full_name,
            'role': u.role,
            'role_id': u.role_id,
            'is_active': u.is_active,
            'is_approved': u.is_approved,
            'email_verified': u.email_verified,
            'created_at': u.created_at.isoformat() if u.created_at else None,
            'last_login': u.last_login.isoformat() if u.last_login else None,
            'is_tour_manager': u.is_tour_manager,
            'is_tour_assistant': u.is_tour_assistant
        } for u in paginated.items]
        
        return jsonify({
            'data': staff_data,
            'pagination': {
                'current_page': paginated.page,
                'total_pages': paginated.pages,
                'total_items': paginated.total,
                'has_next': paginated.has_next,
                'has_prev': paginated.has_prev
            }
        }), 200
        
    except Exception as e:
        print(f"  Error in get_tour_staff: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'data': [],
            'pagination': {
                'current_page': 1,
                'total_pages': 1,
                'total_items': 0,
                'has_next': False,
                'has_prev': False
            }
        }), 200


@admin_bp.route('/tour/staff/<int:staff_id>/suspend', methods=['POST'])
@login_required
def suspend_tour_staff(staff_id):
    """
    Suspend or activate a tour staff member.
    Accessible to: super_admin, admin, tour_manager
    """
    try:
        # Check permission
        if not user_has_component('tour-staff'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Only managers and above can suspend
        if current_user.role not in ['super_admin', 'admin', 'tour_manager']:
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        staff = User.query.get_or_404(staff_id)
        
        # Verify the user is actually tour staff
        if staff.role not in ['tour_manager', 'tour_assistant']:
            return jsonify({'error': 'User is not tour staff'}), 400
        
        # Prevent self-suspension
        if staff.id == current_user.id:
            return jsonify({'error': 'Cannot suspend yourself'}), 400
        
        data = request.json or {}
        is_active = data.get('is_active', False)
        reason = data.get('reason', '')
        
        # Update status
        staff.is_active = is_active
        db.session.commit()
        
        # Log activity
        log_activity(
            user=current_user,
            action='suspend' if not is_active else 'activate',
            resource_type='tour_staff',
            resource_id=staff_id,
            description=f"{'Suspended' if not is_active else 'Activated'} tour staff: {staff.email} - Reason: {reason}"
        )
        
        return jsonify({
            'message': f"Tour staff {staff.full_name} {'suspended' if not is_active else 'activated'} successfully",
            'is_active': staff.is_active
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/staff/stats', methods=['GET'])
@login_required
def get_tour_staff_stats():
    """
    Get tour staff statistics.
    Accessible to: super_admin, admin, tour_manager, tour_assistant
    """
    try:
        if not user_has_component('tour-staff'):
            return jsonify({'error': 'Access denied'}), 403
        
        total = User.query.filter(User.role.in_(['tour_manager', 'tour_assistant'])).count()
        active = User.query.filter(
            User.role.in_(['tour_manager', 'tour_assistant']),
            User.is_active == True
        ).count()
        inactive = total - active
        
        managers = User.query.filter_by(role='tour_manager', is_active=True).count()
        assistants = User.query.filter_by(role='tour_assistant', is_active=True).count()
        
        return jsonify({
            'total': total,
            'active': active,
            'inactive': inactive,
            'managers': managers,
            'assistants': assistants
        }), 200
        
    except Exception as e:
        return jsonify({
            'total': 0,
            'active': 0,
            'inactive': 0,
            'managers': 0,
            'assistants': 0
        }), 500



# ============================================================
# TOUR AVAILABILITY MANAGEMENT
# ============================================================



@admin_bp.route('/tour/admin/availability', methods=['PUT'])
@login_required
@require_permission('tours', 'update')
def update_availability():
    """Update availability for a specific date (block/unblock)"""
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        package_id = data.get('package_id')
        date_str = data.get('date')
        is_blocked = data.get('is_blocked', False)
        block_reason = data.get('block_reason')
        
        if not package_id or not date_str:
            return jsonify({'error': 'Package ID and date are required'}), 400
        
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Check if package exists
        package = TourPackage.query.get(package_id)
        if not package:
            return jsonify({'error': 'Package not found'}), 404
        
        # Find or create availability record
        availability = TourAvailability.query.filter_by(
            package_id=package_id,
            date=target_date
        ).first()
        
        if not availability:
            availability = TourAvailability(
                package_id=package_id,
                date=target_date,
                is_blocked=is_blocked,
                block_reason=block_reason
            )
            db.session.add(availability)
        else:
            availability.is_blocked = is_blocked
            if block_reason is not None:
                availability.block_reason = block_reason
        
        availability.updated_at = datetime.utcnow()
        db.session.commit()
        
        # Log activity
        from services.activity_logger import log_activity
        log_activity(
            user=current_user,
            action='update',
            resource_type='tour_availability',
            resource_id=availability.id,
            description=f'{"Blocked" if is_blocked else "Unblocked"} date {date_str} for package {package.name}'
        )
        
        return jsonify({
            'success': True,
            'message': f'Date {"blocked" if is_blocked else "unblocked"} successfully',
            'availability': availability.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error updating availability: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/tour/admin/availability/bulk', methods=['POST'])
@login_required
@require_permission('tours', 'update')
def bulk_update_availability():
    """Block/unblock multiple dates at once"""
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.get_json()
        package_id = data.get('package_id')
        dates = data.get('dates', [])  # List of date strings
        is_blocked = data.get('is_blocked', True)
        block_reason = data.get('block_reason', 'Bulk block')
        
        if not package_id or not dates:
            return jsonify({'error': 'Package ID and dates are required'}), 400
        
        package = TourPackage.query.get(package_id)
        if not package:
            return jsonify({'error': 'Package not found'}), 404
        
        updated_count = 0
        for date_str in dates:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            
            availability = TourAvailability.query.filter_by(
                package_id=package_id,
                date=target_date
            ).first()
            
            if not availability:
                availability = TourAvailability(
                    package_id=package_id,
                    date=target_date,
                    is_blocked=is_blocked,
                    block_reason=block_reason
                )
                db.session.add(availability)
            else:
                availability.is_blocked = is_blocked
                if block_reason is not None:
                    availability.block_reason = block_reason
            
            updated_count += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{updated_count} dates {"blocked" if is_blocked else "unblocked"}',
            'updated_count': updated_count
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error in bulk update availability: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/admin/availability/<int:package_id>/month', methods=['GET'])
@login_required
@require_permission('tours', 'read')
def get_month_availability(package_id):
    """Get availability for a full month"""
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)
        
        if not year or not month:
            return jsonify({'error': 'Year and month are required'}), 400
        
        # Get first and last day of month
        from calendar import monthrange
        first_day = datetime(year, month, 1).date()
        last_day = datetime(year, month, monthrange(year, month)[1]).date()
        
        # Get all availability for this month
        availabilities = TourAvailability.query.filter(
            TourAvailability.package_id == package_id,
            TourAvailability.date >= first_day,
            TourAvailability.date <= last_day
        ).all()
        
        # Create a map for easy lookup
        availability_map = {}
        for av in availabilities:
            key = av.date.isoformat()
            availability_map[key] = av.to_dict()
        
        # Also get bookings for this month to show on calendar
        from models import TourBooking
        bookings = TourBooking.query.filter(
            TourBooking.package_id == package_id,
            TourBooking.tour_date >= first_day,
            TourBooking.tour_date <= last_day,
            TourBooking.status.in_(['confirmed', 'commitment_pending', 'cleared'])
        ).all()
        
        bookings_map = {}
        for booking in bookings:
            key = booking.tour_date.date().isoformat()
            if key not in bookings_map:
                bookings_map[key] = []
            bookings_map[key].append({
                'id': booking.id,
                'reference': booking.reference,
                'people_count': booking.people_count,
                'status': booking.status
            })
        
        return jsonify({
            'availability': availability_map,
            'bookings': bookings_map
        }), 200
        
    except Exception as e:
        print(f"  Error getting month availability: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/tour/admin/availability/<int:availability_id>', methods=['DELETE'])
@login_required
@require_permission('tours', 'delete')
def delete_availability_record(availability_id):
    """Delete an availability record (reset to default - available)"""
    try:
        if not user_has_component('tours'):
            return jsonify({'error': 'Access denied'}), 403
        
        availability = TourAvailability.query.get_or_404(availability_id)
        
        db.session.delete(availability)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Availability record deleted'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500





 
# ROLES 




@admin_bp.route('/roles', methods=['GET'])
@login_required
def get_roles():
    """Get all roles"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        roles = Role.query.all()
        return jsonify([r.to_dict() for r in roles]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/roles', methods=['POST'])
@login_required
@require_permission('roles', 'create')
def create_role():
    """Create a new role"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        # Check if role already exists
        existing = Role.query.filter_by(name=data['name']).first()
        if existing:
            return jsonify({'error': 'Role already exists'}), 400
        
        role = Role(
            name=data['name'],
            description=data.get('description', ''),
            is_system=False,
            is_active=True,
            created_by_id=current_user.id
        )
        db.session.add(role)
        db.session.commit()
        
        #   Save components if provided
        component_ids = data.get('component_ids', [])
        print(f"  Creating role '{role.name}' with {len(component_ids)} components")
        
        for comp_id in component_ids:
            component = DashboardComponent.query.get(comp_id)
            if component:
                rc = RoleComponent(
                    role_id=role.id,
                    component_id=comp_id,
                    action_overrides={}  # Default: no overrides, all actions allowed
                )
                db.session.add(rc)
                print(f"    Added component: {component.key}")
        
        db.session.commit()
        print(f"  Role '{role.name}' created with {len(component_ids)} components")
        
        return jsonify({
            'message': 'Role created',
            'role': role.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error creating role: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


 
# ROLES 


@admin_bp.route('/roles/<int:role_id>/components/<string:component_key>', methods=['PUT'])
@login_required
def update_role_component_actions_by_key(role_id, component_key):
    """Update action overrides using component key instead of ID"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Find the component by key
        component = DashboardComponent.query.filter_by(key=component_key).first()
        if not component:
            return jsonify({'error': f'Component with key "{component_key}" not found'}), 404
        
        # Get the role-component pair
        role_component = RoleComponent.query.filter_by(
            role_id=role_id,
            component_id=component.id
        ).first()
        
        if not role_component:
            return jsonify({'error': 'Role-component pair not found'}), 404
        
        data = request.json
        action_overrides = data.get('action_overrides', {})
        
        role_component.action_overrides = action_overrides
        db.session.commit()
        
        return jsonify({
            'message': 'Actions updated successfully',
            'action_overrides': action_overrides
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/roles/<int:id>', methods=['PUT'])
@login_required
@require_permission('roles', 'update')
def update_role(id):
    """Update a role"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        role = Role.query.get_or_404(id)
        data = request.json
        
        if role.is_system and data.get('name') != role.name:
            return jsonify({'error': 'Cannot modify system role name'}), 400
        
        if 'name' in data:
            role.name = data['name']
        if 'description' in data:
            role.description = data['description']
        if 'is_active' in data:
            role.is_active = data['is_active']
        
        #   Update components if provided
        if 'component_ids' in data:
            print(f"  Updating role '{role.name}' with {len(data['component_ids'])} components")
            
            # Clear existing components
            RoleComponent.query.filter_by(role_id=role.id).delete()
            
            # Add new components
            for comp_id in data['component_ids']:
                component = DashboardComponent.query.get(comp_id)
                if component:
                    rc = RoleComponent(
                        role_id=role.id,
                        component_id=comp_id,
                        action_overrides={}
                    )
                    db.session.add(rc)
                    print(f"    Added component: {component.key}")
        
        db.session.commit()
        print(f"  Role '{role.name}' updated")
        
        return jsonify({
            'message': 'Role updated',
            'role': role.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error updating role: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500





@admin_bp.route('/roles/<int:id>', methods=['DELETE'])
@login_required
@require_permission('roles', 'delete')
def delete_role(id):
    """Delete a role"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        role = Role.query.get_or_404(id)
        
        if role.is_system:
            return jsonify({'error': 'Cannot delete system role'}), 400
        
        if role.users and len(role.users) > 0:
            return jsonify({'error': 'Cannot delete role with assigned users'}), 400
        
        db.session.delete(role)
        db.session.commit()
        return jsonify({'message': 'Role deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/debug/user-components', methods=['GET'])
@login_required
def debug_user_components():
    """Debug: Check what components a user has"""
    try:
        from services.component_service import ComponentService
        
        user_id = request.args.get('user_id', type=int)
        if user_id:
            user = User.query.get(user_id)
        else:
            user = current_user
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        components = ComponentService.get_user_components(user.id)
        
        return jsonify({
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'role': user.role,
                'role_id': user.role_id
            },
            'components': [c.to_dict() for c in components],
            'component_count': len(components)
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500





 
# ROLE COMPONENT MANAGEMENT 


@admin_bp.route('/roles/<int:role_id>/components/<int:component_id>', methods=['PUT'])
@login_required
def update_role_component_actions_simple(role_id, component_id):
    """Simple version - Update action overrides"""
    try:
        print(f"🔍 Simple update: role {role_id}, component {component_id}")
        
        # Check permission
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Get the role-component pair
        role_component = RoleComponent.query.filter_by(
            role_id=role_id,
            component_id=component_id
        ).first()
        
        if not role_component:
            return jsonify({'error': 'Role-component pair not found'}), 404
        
        data = request.json
        action_overrides = data.get('action_overrides', {})
        
        # Simple update
        role_component.action_overrides = action_overrides
        db.session.commit()
        
        return jsonify({
            'message': 'Actions updated successfully',
            'action_overrides': action_overrides
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/roles/<int:role_id>/components', methods=['POST'])
@login_required
@require_permission('roles', 'update')
def assign_component_to_role(role_id):
    """Assign a component to a role with action overrides"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        role = Role.query.get_or_404(role_id)
        data = request.json
        component_id = data.get('component_id')
        action_overrides = data.get('action_overrides', {})
        
        if not component_id:
            return jsonify({'error': 'Component ID is required'}), 400
        
        component = DashboardComponent.query.get_or_404(component_id)
        
        # Check if already assigned
        existing = RoleComponent.query.filter_by(
            role_id=role_id,
            component_id=component_id
        ).first()
        
        if existing:
            return jsonify({'error': 'Component already assigned to this role'}), 400
        
        # Create new role-component with action overrides
        role_component = RoleComponent(
            role_id=role_id,
            component_id=component_id,
            action_overrides=action_overrides
        )
        db.session.add(role_component)
        db.session.commit()
        
        return jsonify({
            'message': 'Component assigned to role',
            'role_component': role_component.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error in assign_component_to_role: {e}")
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/roles/<int:role_id>/components/<int:component_id>', methods=['DELETE'])
@login_required
@require_permission('roles', 'update')
def remove_component_from_role(role_id, component_id):
    """Remove a component from a role"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        role_component = RoleComponent.query.filter_by(
            role_id=role_id,
            component_id=component_id
        ).first_or_404()
        
        db.session.delete(role_component)
        db.session.commit()
        
        return jsonify({'message': 'Component removed from role'}), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"  Error in remove_component_from_role: {e}")
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/roles/<int:role_id>/components', methods=['GET'])
@login_required
@require_permission('roles', 'read')
def get_role_components(role_id):
    """Get all components assigned to a role with their actions"""
    try:
        if not user_has_component('roles'):
            return jsonify({'error': 'Access denied'}), 403
        
        role = Role.query.get_or_404(role_id)
        
        role_components = RoleComponent.query.filter_by(role_id=role_id).all()
        
        return jsonify({
            'role': role.to_dict(),
            'components': [rc.to_dict() for rc in role_components]
        }), 200
        
    except Exception as e:
        print(f"  Error in get_role_components: {e}")
        return jsonify({'error': str(e)}), 500


 
# PERMISSIONS 



@admin_bp.route('/permissions/me', methods=['GET'])
@login_required
def get_my_permissions():
    """Get current user's permissions and components"""
    try:
        from permission_service import get_user_permissions as get_perms
        from services.component_service import ComponentService
        
        permissions = get_perms(current_user)
        
        #   Get components for the current user
        components = ComponentService.get_user_components(current_user.id)
        
        #   Debug logging
        print(f"🔍 User {current_user.email} (role: {current_user.role}, role_id: {current_user.role_id})")
        print(f"📦 Components found: {len(components)}")
        for comp in components:
            print(f"  - {comp.key}: {comp.label}")
        
        return jsonify({
            'permissions': permissions,
            'components': [c.to_dict() for c in components] if components else [],
            'role': current_user.role,
            'role_id': current_user.role_id,
            'user_id': current_user.id,
            'email': current_user.email,
            'full_name': current_user.full_name,
            'is_super_admin': current_user.is_super_admin()
        }), 200
    except Exception as e:
        print(f"  Error in get_my_permissions: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'permissions': {},
            'components': [],
            'role': current_user.role if hasattr(current_user, 'role') else 'user',
            'role_id': current_user.role_id if hasattr(current_user, 'role_id') else None,
            'user_id': current_user.id if hasattr(current_user, 'id') else None,
            'email': current_user.email if hasattr(current_user, 'email') else None,
            'full_name': current_user.full_name if hasattr(current_user, 'full_name') else None,
            'is_super_admin': current_user.is_super_admin() if hasattr(current_user, 'is_super_admin') else False
        }), 200






@admin_bp.route('/permissions/resources', methods=['GET'])
@login_required
def get_permission_resources():
    """Get all available permission resources (components)"""
    try:
        components = DashboardComponent.query.filter_by(is_active=True).all()
        
        return jsonify([{
            'id': c.id,  
            'name': c.key,
            'label': c.label,
            'icon': c.icon,
            'description': c.description,
            'actions': ['create', 'read', 'update', 'delete', 'approve', 'reject']
        } for c in components]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/permissions/users/<int:user_id>', methods=['GET'])
@login_required
def get_user_permissions(user_id):
    """Get permissions for a specific user"""
    try:
        # Check if user has access to permissions component
        if not user_has_component('permissions'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Only super admin can view other users' permissions
        if current_user.role != 'super_admin' and current_user.id != user_id:
            return jsonify({'error': 'Permission denied'}), 403
        
        user = User.query.get_or_404(user_id)
        
        # Get custom permissions from database
        custom_perms = UserPermission.query.filter_by(user_id=user_id).all()
        
        # Get role defaults based on user's role
        from permission_service import ROLE_PERMISSIONS
        role_defaults = ROLE_PERMISSIONS.get(user.role, {})
        
        # Get effective permissions
        from permission_service import get_user_permissions
        effective_permissions = get_user_permissions(user)
        
        return jsonify({
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'role': user.role,
                'is_active': user.is_active,
                'is_tour_manager': user.is_tour_manager,
                'is_tour_assistant': user.is_tour_assistant
            },
            'custom_permissions': [{
                'id': p.id,
                'resource': p.resource,
                'action': p.action,
                'is_allowed': p.is_allowed
            } for p in custom_perms],
            'role_defaults': role_defaults,
            'effective_permissions': effective_permissions
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/permissions/users/<int:user_id>', methods=['POST'])
@login_required
@require_permission('permissions', 'update')
def set_user_permission(user_id):
    """Set a custom permission for a user"""
    try:
        if not user_has_component('permissions'):
            return jsonify({'error': 'Access denied'}), 403
        
        if current_user.role != 'super_admin':
            return jsonify({'error': 'Super admin only'}), 403
        
        data = request.json
        resource = data.get('resource')
        action = data.get('action')
        is_allowed = data.get('is_allowed', True)
        
        if not resource or not action:
            return jsonify({'error': 'Resource and action required'}), 400
        
        # Check if permission already exists
        perm = UserPermission.query.filter_by(
            user_id=user_id,
            resource=resource,
            action=action
        ).first()
        
        if perm:
            perm.is_allowed = is_allowed
            perm.updated_at = datetime.utcnow()
        else:
            perm = UserPermission(
                user_id=user_id,
                resource=resource,
                action=action,
                is_allowed=is_allowed,
                created_by=current_user.id
            )
            db.session.add(perm)
        
        db.session.commit()
        
        log_activity(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action='update',
            resource_type='permissions',
            resource_id=user_id,
            description=f'Set {resource}:{action} to {is_allowed} for user {user_id}'
        )
        
        return jsonify({'message': 'Permission set', 'id': perm.id}), 200
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/permissions/users/<int:user_id>/<int:perm_id>', methods=['DELETE'])
@login_required
@require_permission('permissions', 'delete')
def delete_user_permission(user_id, perm_id):
    """Delete a custom permission"""
    try:
        if not user_has_component('permissions'):
            return jsonify({'error': 'Access denied'}), 403
        
        if current_user.role != 'super_admin':
            return jsonify({'error': 'Super admin only'}), 403
        
        perm = UserPermission.query.get_or_404(perm_id)
        if perm.user_id != user_id:
            return jsonify({'error': 'Permission not found for this user'}), 404
        
        db.session.delete(perm)
        db.session.commit()
        
        log_activity(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action='delete',
            resource_type='permissions',
            resource_id=user_id,
            description=f'Deleted permission for user {user_id}'
        )
        
        return jsonify({'message': 'Permission removed'}), 200
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


 
# ACTIVITIES 

@admin_bp.route('/activities', methods=['GET'])
@login_required
def get_activities():
    """Get user's activities"""
    try:
        if not user_has_component('activities'):
            return jsonify({'error': 'Access denied'}), 403
        
        limit = request.args.get('limit', 20, type=int)
        
        if current_user.role == 'super_admin':
            activities = ActivityLog.query.order_by(
                ActivityLog.created_at.desc()
            ).limit(limit).all()
        else:
            activities = ActivityLog.query.filter_by(
                user_id=current_user.id
            ).order_by(
                ActivityLog.created_at.desc()
            ).limit(limit).all()
        
        return jsonify({
            'activities': [a.to_dict() for a in activities]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500











 
# UPLOAD ROUTES 

@admin_bp.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """Upload a file"""
    try:
        from werkzeug.utils import secure_filename
        from app import allowed_file, app
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        folder = request.form.get('folder', 'general')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400
        
        safe_folder = secure_filename(folder)
        target_dir = os.path.join(app.config['UPLOAD_FOLDER'], safe_folder)
        os.makedirs(target_dir, exist_ok=True)
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{secure_filename(file.filename)}"
        filepath = os.path.join(target_dir, filename)
        file.save(filepath)
        
        return jsonify({
            'url': f"/uploads/{safe_folder}/{filename}",
            'filename': filename,
            'message': 'File uploaded successfully'
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500






@admin_bp.route('/referral/links', methods=['GET'])
@login_required
def get_referral_links():
    """Get all referral links"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        links = ReferralLink.query.order_by(ReferralLink.created_at.desc()).all()
        return jsonify([l.to_dict() for l in links]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


DEFAULT_DESTINATION_URL = 'https://shop.mountkenyamilk.co.ke'

@admin_bp.route('/referral/links', methods=['POST'])
@login_required
@require_permission('partner-links', 'create')
def create_referral_link():
    """Create a new referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        data = request.json
        
        link = ReferralLink(
            user_id=current_user.id,
            name=data.get('name'),
            destination_url=DEFAULT_DESTINATION_URL,
            campaign_name=data.get('campaign_name'),
            is_active=data.get('is_active', True)
        )
        link.generate_code()
        db.session.add(link)
        db.session.commit()
        
        return jsonify({
            'message': 'Link created', 
            'link': link.to_dict(base_url=request.host_url.rstrip('/'))
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/referral/links/<int:link_id>', methods=['PUT'])
@login_required
@require_permission('partner-links', 'update')
def update_referral_link(link_id):
    """Update a referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        data = request.json
        
        if 'name' in data:
            link.name = data['name']
        if 'campaign_name' in data:
            link.campaign_name = data['campaign_name']
        if 'is_active' in data:
            link.is_active = data['is_active']
        
        db.session.commit()
        return jsonify({
            'message': 'Link updated', 
            'link': link.to_dict(base_url=request.host_url.rstrip('/'))
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500





@admin_bp.route('/referral/links/<int:link_id>', methods=['DELETE'])
@login_required
@require_permission('partner-links', 'delete')
def delete_referral_link(link_id):
    """Delete a referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        db.session.delete(link)
        db.session.commit()
        return jsonify({'message': 'Link deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/referral/links/<int:link_id>/clicks', methods=['GET'])
@login_required
def get_referral_clicks(link_id):
    """Get clicks for a referral link"""
    try:
        if not user_has_component('partner-analytics'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        days = request.args.get('days', 30, type=int)
        
        from datetime import timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        
        clicks = ReferralClick.query.filter(
            ReferralClick.link_id == link_id,
            ReferralClick.clicked_at >= start_date
        ).order_by(ReferralClick.clicked_at.desc()).all()
        
        return jsonify({
            'link': link.to_dict(),
            'clicks': [c.to_dict() for c in clicks],
            'total': len(clicks)
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/referral/links/<int:link_id>/convert', methods=['POST'])
@login_required
@require_permission('partner-links', 'update')
def convert_referral_link(link_id):
    """Record a conversion for a referral link"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        link = ReferralLink.query.get_or_404(link_id)
        link.record_conversion()
        
        return jsonify({'message': 'Conversion recorded', 'link': link.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/referral/stats', methods=['GET'])
@login_required
def get_referral_stats():
    """Get referral statistics"""
    try:
        if not user_has_component('partner-analytics'):
            return jsonify({'error': 'Access denied'}), 403
        
        total_links = ReferralLink.query.count()
        total_clicks = db.session.query(db.func.sum(ReferralLink.total_clicks)).scalar() or 0
        total_conversions = db.session.query(db.func.sum(ReferralLink.conversions)).scalar() or 0
        
        return jsonify({
            'total_links': total_links,
            'total_clicks': total_clicks,
            'total_conversions': total_conversions,
            'conversion_rate': round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/referral/top-links', methods=['GET'])
@login_required
def get_top_referral_links():
    """Get top referral links"""
    try:
        if not user_has_component('partner-analytics'):
            return jsonify({'error': 'Access denied'}), 403
        
        limit = request.args.get('limit', 3, type=int)
        sort_by = request.args.get('sort_by', 'clicks')
        
        if sort_by == 'clicks':
            links = ReferralLink.query.order_by(ReferralLink.total_clicks.desc()).limit(limit).all()
        elif sort_by == 'conversions':
            links = ReferralLink.query.order_by(ReferralLink.conversions.desc()).limit(limit).all()
        else:
            links = ReferralLink.query.order_by(ReferralLink.created_at.desc()).limit(limit).all()
        
        return jsonify([l.to_dict() for l in links]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/referral/partner/<int:partner_id>/stats', methods=['GET'])
@login_required
def get_partner_stats(partner_id):
    """Get stats for a specific partner"""
    try:
        if not user_has_component('partners'):
            return jsonify({'error': 'Access denied'}), 403
        
        partner = User.query.get_or_404(partner_id)
        
        # Check if user is actually a partner
        if partner.role != 'partner':
            return jsonify({'error': 'User is not a partner'}), 400
        
        # Get referral links for this partner
        links = ReferralLink.query.filter_by(user_id=partner_id).all()
        
        total_links = len(links)
        total_clicks = sum(link.total_clicks for link in links) if links else 0
        total_conversions = sum(link.conversions for link in links) if links else 0
        total_unique_clicks = sum(link.unique_clicks for link in links) if links else 0
        
        # Get recent links (last 5)
        recent_links = ReferralLink.query.filter_by(user_id=partner_id)\
            .order_by(ReferralLink.created_at.desc())\
            .limit(5).all()
        
        return jsonify({
            'partner_id': partner.id,
            'full_name': partner.full_name,
            'email': partner.email,
            'referral_code': partner.referral_code,
            'is_active': partner.is_active,
            'total_links': total_links,
            'total_clicks': total_clicks,
            'total_conversions': total_conversions,
            'total_unique_clicks': total_unique_clicks,
            'conversion_rate': round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0,
            'links': [l.to_dict() for l in recent_links]
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/referral/partners', methods=['GET'])
@login_required
def get_all_partners():
    """Get all partners with their stats"""
    try:
        if not user_has_component('partners'):
            return jsonify({'error': 'Access denied'}), 403
        
        partners = User.query.filter_by(role='partner').order_by(User.full_name).all()
        
        result = []
        for partner in partners:
            links = ReferralLink.query.filter_by(user_id=partner.id).all()
            total_clicks = sum(link.total_clicks for link in links) if links else 0
            total_conversions = sum(link.conversions for link in links) if links else 0
            
            result.append({
                'id': partner.id,
                'full_name': partner.full_name,
                'email': partner.email,
                'referral_code': partner.referral_code,
                'is_active': partner.is_active,
                'total_links': len(links),
                'total_clicks': total_clicks,
                'total_conversions': total_conversions,
                'conversion_rate': round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0,
                'created_at': partner.created_at.isoformat() if partner.created_at else None
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/referral/partners/all', methods=['GET'])
@login_required
def get_all_partners_with_stats():
    """Get all partners with their stats"""
    try:
        if not user_has_component('partners'):
            return jsonify({'error': 'Access denied'}), 403
        
        partners = User.query.filter_by(role='partner').order_by(User.full_name).all()
        
        result = []
        for partner in partners:
            links = ReferralLink.query.filter_by(user_id=partner.id).all()
            total_clicks = sum(link.total_clicks for link in links) if links else 0
            total_conversions = sum(link.conversions for link in links) if links else 0
            total_unique_clicks = sum(link.unique_clicks for link in links) if links else 0
            
            result.append({
                'id': partner.id,
                'full_name': partner.full_name,
                'email': partner.email,
                'referral_code': partner.referral_code,
                'is_active': partner.is_active,
                'total_links': len(links),
                'total_clicks': total_clicks,
                'total_conversions': total_conversions,
                'total_unique_clicks': total_unique_clicks,
                'conversion_rate': round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0,
                'created_at': partner.created_at.isoformat() if partner.created_at else None,
                'links': [l.to_dict() for l in links[:5]]  # Show last 5 links
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/referral/partner/<int:partner_id>/links', methods=['POST'])
@login_required
@require_permission('partner-links', 'create')
def create_partner_links(partner_id):
    """Create a referral link for a specific partner"""
    try:
        if not user_has_component('partner-links'):
            return jsonify({'error': 'Access denied'}), 403
        
        partner = User.query.get_or_404(partner_id)
        
        if partner.role != 'partner':
            return jsonify({'error': 'User is not a partner'}), 400
        
        data = request.json
        
        link = ReferralLink(
            user_id=partner_id,
            name=data.get('name'),
            destination_url=data.get('destination_url'),
            campaign_name=data.get('campaign_name'),
            is_active=data.get('is_active', True)
        )
        link.generate_code()
        db.session.add(link)
        db.session.commit()
        
        return jsonify({'message': 'Link created', 'link': link.to_dict()}), 201
        
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500



@admin_bp.route('/referral/analytics', methods=['GET'])
@login_required
def get_referral_analytics():
    """Get referral analytics for the logged-in partner"""
    try:
        if not user_has_component('partner-analytics'):
            return jsonify({'error': 'Access denied'}), 403
        
        # Only partners can access this
        if current_user.role != 'partner':
            return jsonify({'error': 'Partner access required'}), 403
        
        # Get days parameter (default: 30)
        days = request.args.get('days', 30, type=int)
        days = min(max(days, 1), 365)
        
        from datetime import timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get ONLY the logged-in user's referral links
        links = ReferralLink.query.filter_by(user_id=current_user.id).all()
        link_ids = [l.id for l in links] if links else []
        
        # ============================================================
        # 1. OVERVIEW STATISTICS
        # ============================================================
        
        total_links = len(links)
        total_clicks = sum(l.total_clicks for l in links) if links else 0
        total_unique_clicks = sum(l.unique_clicks for l in links) if links else 0
        total_conversions = sum(l.conversions for l in links) if links else 0
        
        recent_links = len([l for l in links if l.created_at >= start_date]) if links else 0
        recent_clicks = sum(l.total_clicks for l in links if l.created_at >= start_date) if links else 0
        
        conversion_rate = round((total_conversions / total_clicks * 100), 2) if total_clicks > 0 else 0
        
        # ============================================================
        # 2. TOP PERFORMING LINKS
        # ============================================================
        
        top_links = sorted(links, key=lambda x: x.total_clicks, reverse=True)[:10] if links else []
        
        top_links_data = [{
            'id': l.id,
            'name': l.name,
            'link_code': l.link_code,
            'total_clicks': l.total_clicks,
            'unique_clicks': l.unique_clicks,
            'conversions': l.conversions,
            'conversion_rate': round((l.conversions / l.total_clicks * 100), 2) if l.total_clicks > 0 else 0,
            'created_at': l.created_at.isoformat() if l.created_at else None
        } for l in top_links]
        
        # ============================================================
        # 3. DAILY TREND DATA - FIXED
        # ============================================================
        
        daily_data = {}
        
        # Create date range
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=i)
            date_key = date.strftime('%Y-%m-%d')
            date_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            date_end = date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            # Count clicks for this day for this partner's links
            day_clicks = 0
            if link_ids:
                day_clicks = ReferralClick.query.filter(
                    ReferralClick.link_id.in_(link_ids),
                    ReferralClick.clicked_at >= date_start,
                    ReferralClick.clicked_at <= date_end
                ).count()
            
            # Also count conversions for this day
            day_conversions = 0
            if link_ids:
                day_conversions = ReferralClick.query.filter(
                    ReferralClick.link_id.in_(link_ids),
                    ReferralClick.clicked_at >= date_start,
                    ReferralClick.clicked_at <= date_end,
                    ReferralClick.converted == True
                ).count()
            
            daily_data[date_key] = {
                'date': date_key,
                'clicks': day_clicks,
                'conversions': day_conversions
            }
        
        # Sort dates (oldest to newest)
        sorted_dates = sorted(daily_data.keys())
        daily_clicks = [daily_data[d]['clicks'] for d in sorted_dates]
        daily_conversions = [daily_data[d]['conversions'] for d in sorted_dates]
        daily_dates = [d for d in sorted_dates]
        
        # ============================================================
        # 4. TOP SOURCES - FIXED
        # ============================================================
        
        source_data = {}
        if link_ids:
            # Get all clicks for partner's links
            all_clicks = ReferralClick.query.filter(
                ReferralClick.link_id.in_(link_ids)
            ).all()
            
            for click in all_clicks:
                referrer = click.referrer_url or 'Direct'
                
                # Try to extract domain from URL
                if referrer and referrer != 'Direct':
                    import re
                    # Remove protocol
                    clean_referrer = re.sub(r'^https?://', '', referrer)
                    # Get domain (first part before / or ?)
                    domain_match = re.match(r'^([^/\?]+)', clean_referrer)
                    if domain_match:
                        domain = domain_match.group(1)
                        # Clean up common prefixes
                        domain = re.sub(r'^www\.', '', domain)
                        # Limit domain length for display
                        if len(domain) > 30:
                            domain = domain[:27] + '...'
                        referrer = domain
                    else:
                        referrer = clean_referrer
                
                source_data[referrer] = source_data.get(referrer, 0) + 1
        
        # Sort by count and get top sources
        sorted_sources = sorted(source_data.items(), key=lambda x: x[1], reverse=True)
        top_sources = [{'source': s, 'count': c} for s, c in sorted_sources[:10]]
        
        # If no source data, add a placeholder
        if not top_sources and total_clicks > 0:
            top_sources = [{'source': 'Direct', 'count': total_clicks}]
        
        # ============================================================
        # 5. RECENT ACTIVITY
        # ============================================================
        
        recent_clicks_list = []
        if link_ids:
            recent_clicks_list = ReferralClick.query.filter(
                ReferralClick.link_id.in_(link_ids)
            ).order_by(
                ReferralClick.clicked_at.desc()
            ).limit(20).all()
        
        recent_activity = [{
            'id': c.id,
            'link_name': c.link.name if c.link else 'Unknown',
            'link_code': c.link.link_code if c.link else 'Unknown',
            'clicked_at': c.clicked_at.isoformat() if c.clicked_at else None,
            'referrer_url': c.referrer_url,
            'converted': c.converted
        } for c in recent_clicks_list]
        
        # ============================================================
        # 6. REFERRAL CODE
        # ============================================================
        
        referral_code = current_user.referral_code or 'No code yet'
        
        # ============================================================
        # RESPONSE 
        # ============================================================
        
        return jsonify({
            'overview': {
                'total_links': total_links,
                'total_clicks': total_clicks,
                'total_unique_clicks': total_unique_clicks,
                'total_conversions': total_conversions,
                'conversion_rate': conversion_rate,
                'recent_links': recent_links,
                'recent_clicks': recent_clicks,
                'period_days': days,
                'referral_code': referral_code
            },
            'top_links': top_links_data,
            'daily_trend': {
                'dates': daily_dates,
                'clicks': daily_clicks,
                'conversions': daily_conversions
            },
            'top_sources': top_sources,
            'recent_activity': recent_activity,
            'filters': {
                'days': days,
                'start_date': start_date.isoformat() if start_date else None,
                'end_date': datetime.utcnow().isoformat()
            }
        }), 200
        
    except Exception as e:
        print(f"  Error in get_referral_analytics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500




@admin_bp.route('/referral/track-nav', methods=['POST'])
def track_referral_navigation():
    """
    Track referral navigation clicks and behavior.
    This is a public endpoint - no authentication required.
    """
    try:
        #   Try to get JSON data, return empty dict if fails
        try:
            data = request.get_json()
            if data is None:
                # Try to parse as form data or fallback
                data = request.form.to_dict() or {}
        except Exception:
            data = {}
        
        if not data:
            return jsonify({'success': True, 'message': 'No data provided'}), 200
        
        referral_code = data.get('referralCode')
        session_id = data.get('sessionId')
        action = data.get('action', 'nav_click')
        
        if not referral_code:
            return jsonify({'success': True, 'message': 'No referral code'}), 200
        
        # Create tracking entry
        from models import ReferralNavigation
        
        track_entry = ReferralNavigation(
            referral_code=referral_code,
            session_id=session_id,
            action=action,
            link_text=data.get('linkText'),
            link_href=data.get('linkHref'),
            link_id=data.get('linkId'),
            link_class=data.get('linkClass'),
            page_url=data.get('pageUrl'),
            page_title=data.get('pageTitle'),
            referrer_url=data.get('referrerUrl'),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            screen_size=data.get('screenSize'),
            time_spent=data.get('timeSpent')
        )
        
        db.session.add(track_entry)
        db.session.commit()
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        print(f"  Error tracking referral navigation: {e}")
        return jsonify({'success': False, 'error': str(e)}), 200



def get_components_for_role(role):
    """Get default components for a role"""
    role_components = {
        'super_admin': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'products', 'label': 'Products', 'icon': 'fas fa-box', 'section': 'Main'},
            {'key': 'blog', 'label': 'Blog', 'icon': 'fas fa-blog', 'section': 'Content'},
            {'key': 'jobs', 'label': 'Jobs', 'icon': 'fas fa-briefcase', 'section': 'Content'},
            {'key': 'outlets', 'label': 'Outlets', 'icon': 'fas fa-store', 'section': 'Main'},
            {'key': 'statistics', 'label': 'Statistics', 'icon': 'fas fa-chart-bar', 'section': 'Analytics'},
            {'key': 'contacts', 'label': 'Contacts', 'icon': 'fas fa-address-book', 'section': 'Main'},
            {'key': 'newsletter', 'label': 'Newsletter', 'icon': 'fas fa-envelope', 'section': 'Content'},
            {'key': 'users', 'label': 'Users', 'icon': 'fas fa-users', 'section': 'Admin'},
            {'key': 'permissions', 'label': 'Permissions', 'icon': 'fas fa-lock', 'section': 'Admin'},
            {'key': 'roles', 'label': 'Roles', 'icon': 'fas fa-user-tag', 'section': 'Admin'},
            {'key': 'tours', 'label': 'Tours', 'icon': 'fas fa-map-marked-alt', 'section': 'Tour'},
            {'key': 'tour-packages', 'label': 'Tour Packages', 'icon': 'fas fa-boxes', 'section': 'Tour'},
            {'key': 'tour-calendar', 'label': 'Tour Calendar', 'icon': 'fas fa-calendar-alt', 'section': 'Tour'},
            {'key': 'tour-payments', 'label': 'Tour Payments', 'icon': 'fas fa-credit-card', 'section': 'Tour'},
            {'key': 'tour-reports', 'label': 'Tour Reports', 'icon': 'fas fa-file-alt', 'section': 'Tour'},
            {'key': 'tour-staff', 'label': 'Tour Staff', 'icon': 'fas fa-user-tie', 'section': 'Tour'},
            {'key': 'partners', 'label': 'Partners', 'icon': 'fas fa-handshake', 'section': 'Partners'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'},
            {'key': 'activities', 'label': 'Activities', 'icon': 'fas fa-activity', 'section': 'Admin'}
        ],
        'admin': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'products', 'label': 'Products', 'icon': 'fas fa-box', 'section': 'Main'},
            {'key': 'blog', 'label': 'Blog', 'icon': 'fas fa-blog', 'section': 'Content'},
            {'key': 'jobs', 'label': 'Jobs', 'icon': 'fas fa-briefcase', 'section': 'Content'},
            {'key': 'outlets', 'label': 'Outlets', 'icon': 'fas fa-store', 'section': 'Main'},
            {'key': 'statistics', 'label': 'Statistics', 'icon': 'fas fa-chart-bar', 'section': 'Analytics'},
            {'key': 'contacts', 'label': 'Contacts', 'icon': 'fas fa-address-book', 'section': 'Main'},
            {'key': 'newsletter', 'label': 'Newsletter', 'icon': 'fas fa-envelope', 'section': 'Content'},
            {'key': 'users', 'label': 'Users', 'icon': 'fas fa-users', 'section': 'Admin'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'}
        ],
        'tour_manager': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'tours', 'label': 'Tours', 'icon': 'fas fa-map-marked-alt', 'section': 'Tour'},
            {'key': 'tour-packages', 'label': 'Tour Packages', 'icon': 'fas fa-boxes', 'section': 'Tour'},
            {'key': 'tour-calendar', 'label': 'Tour Calendar', 'icon': 'fas fa-calendar-alt', 'section': 'Tour'},
            {'key': 'tour-payments', 'label': 'Tour Payments', 'icon': 'fas fa-credit-card', 'section': 'Tour'},
            {'key': 'tour-reports', 'label': 'Tour Reports', 'icon': 'fas fa-file-alt', 'section': 'Tour'},
            {'key': 'tour-staff', 'label': 'Tour Staff', 'icon': 'fas fa-user-tie', 'section': 'Tour'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'}
        ],
        'tour_assistant': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'tours', 'label': 'Tours', 'icon': 'fas fa-map-marked-alt', 'section': 'Tour'},
            {'key': 'tour-calendar', 'label': 'Tour Calendar', 'icon': 'fas fa-calendar-alt', 'section': 'Tour'},
            {'key': 'tour-payments', 'label': 'Tour Payments', 'icon': 'fas fa-credit-card', 'section': 'Tour'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'}
        ],
        'partner': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'partners', 'label': 'Partners', 'icon': 'fas fa-handshake', 'section': 'Partners'},
            {'key': 'partner-links', 'label': 'Partner Links', 'icon': 'fas fa-link', 'section': 'Partners'},
            {'key': 'partner-analytics', 'label': 'Partner Analytics', 'icon': 'fas fa-chart-line', 'section': 'Partners'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'}
        ],
        'user': [
            {'key': 'overview', 'label': 'Overview', 'icon': 'fas fa-home', 'section': 'Main'},
            {'key': 'profile', 'label': 'Profile', 'icon': 'fas fa-user', 'section': 'Admin'}
        ]
    }
   
    
    return role_components.get(role, role_components['user'])