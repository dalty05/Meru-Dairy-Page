
# ============================================================
# DEFAULT DASHBOARD COMPONENTS 
# SEEDS ON NEW INSTANCE CREATION
# ============================================================

DEFAULT_COMPONENTS = [
    # Core Components
    {
        'key': 'overview',
        'label': 'Overview',
        'icon': 'fas fa-chart-pie',
        'component_name': 'Overview',
        'path': '/admin/dashboard',
        'description': 'Dashboard overview with statistics',
        'section': 'Core',
        'order': 1,
        'is_active': True
    },
    {
        'key': 'profile',
        'label': 'My Profile',
        'icon': 'fas fa-user-circle',
        'component_name': 'MyProfile',
        'path': '/admin/profile',
        'description': 'View and manage your profile',
        'section': 'Account',
        'order': 2,
        'is_active': True
    },
    
    # Content Management
    {
        'key': 'products',
        'label': 'Products',
        'icon': 'fas fa-boxes',
        'component_name': 'ProductsManagement',
        'path': '/admin/products',
        'description': 'Manage product catalog',
        'section': 'Content',
        'order': 10,
        'is_active': True
    },
    {
        'key': 'blog',
        'label': 'Blog',
        'icon': 'fas fa-newspaper',
        'component_name': 'BlogManagement',
        'path': '/admin/blog',
        'description': 'Manage blog posts',
        'section': 'Content',
        'order': 11,
        'is_active': True
    },
    {
        'key': 'jobs',
        'label': 'Jobs',
        'icon': 'fas fa-briefcase',
        'component_name': 'JobManagement',
        'path': '/admin/jobs',
        'description': 'Manage job listings',
        'section': 'Content',
        'order': 12,
        'is_active': True
    },
    {
        'key': 'outlets',
        'label': 'Outlets',
        'icon': 'fas fa-store',
        'component_name': 'OutletManagement',
        'path': '/admin/outlets',
        'description': 'Manage store locations',
        'section': 'Content',
        'order': 13,
        'is_active': True
    },
    {
        'key': 'newsletter',
        'label': 'Newsletter',
        'icon': 'fas fa-envelope',
        'component_name': 'NewsletterManagement',
        'path': '/admin/newsletter',
        'description': 'Manage newsletter subscribers',
        'section': 'Content',
        'order': 14,
        'is_active': True
    },
    {
        'key': 'contacts',
        'label': 'Contact Messages',
        'icon': 'fas fa-comments',
        'component_name': 'ContactManagement',
        'path': '/admin/contacts',
        'description': 'Manage contact messages',
        'section': 'Content',
        'order': 15,
        'is_active': True
    },
    
    # Tour Management
    {
        'key': 'tours',
        'label': 'Tour Bookings',
        'icon': 'fas fa-ticket-alt',
        'component_name': 'TourManagerBookings',
        'path': '/admin/tours',
        'description': 'Manage tour bookings',
        'section': 'Tours',
        'order': 20,
        'is_active': True
    },
    {
        'key': 'tour-packages',
        'label': 'Tour Packages',
        'icon': 'fas fa-tag',
        'component_name': 'TourManagerPackages',
        'path': '/admin/tour-packages',
        'description': 'Manage tour packages',
        'section': 'Tours',
        'order': 21,
        'is_active': True
    },
    {
        'key': 'tour-calendar',
        'label': 'Tour Calendar',
        'icon': 'fas fa-calendar-alt',
        'component_name': 'TourManagerCalendar',
        'path': '/admin/tour-calendar',
        'description': 'View tour calendar',
        'section': 'Tours',
        'order': 22,
        'is_active': True
    },
    {
        'key': 'tour-payments',
        'label': 'Tour Payments',
        'icon': 'fas fa-money-bill-wave',
        'component_name': 'TourManagerPayments',
        'path': '/admin/tour-payments',
        'description': 'Manage tour payments',
        'section': 'Tours',
        'order': 23,
        'is_active': True
    },
    {
        'key': 'tour-reports',
        'label': 'Tour Reports',
        'icon': 'fas fa-file-alt',
        'component_name': 'TourManagerReports',
        'path': '/admin/tour-reports',
        'description': 'View tour reports',
        'section': 'Tours',
        'order': 24,
        'is_active': True
    },
    {
        'key': 'tour-staff',
        'label': 'Tour Staff',
        'icon': 'fas fa-users',
        'component_name': 'TourStaffManagement',
        'path': '/admin/tour-staff',
        'description': 'Manage tour staff',
        'section': 'Tours',
        'order': 25,
        'is_active': True
    },
    
    # Partner Management
    {
        'key': 'partners',
        'label': 'Partner Management',
        'icon': 'fas fa-handshake',
        'component_name': 'PartnerManagement',
        'path': '/admin/partners',
        'description': 'Manage partners',
        'section': 'Partners',
        'order': 30,
        'is_active': True
    },
    {
        'key': 'partner-links',
        'label': 'Referral Links',
        'icon': 'fas fa-link',
        'component_name': 'PartnerReferralLinks',
        'path': '/admin/partner-links',
        'description': 'Manage referral links',
        'section': 'Partners',
        'order': 31,
        'is_active': True
    },
    {
        'key': 'partner-analytics',
        'label': 'Referral Analytics',
        'icon': 'fas fa-chart-line',
        'component_name': 'PartnerAnalytics',
        'path': '/admin/partner-analytics',
        'description': 'View referral analytics',
        'section': 'Partners',
        'order': 32,
        'is_active': True
    },
    
    # Administration
    {
        'key': 'users',
        'label': 'User Management',
        'icon': 'fas fa-users-cog',
        'component_name': 'UserManagement',
        'path': '/admin/users',
        'description': 'Manage system users',
        'section': 'Administration',
        'order': 40,
        'is_active': True
    },
    {
        'key': 'roles',
        'label': 'Role Management',
        'icon': 'fas fa-user-tag',
        'component_name': 'RoleManager',
        'path': '/admin/roles',
        'description': 'Manage roles and permissions',
        'section': 'Administration',
        'order': 41,
        'is_active': True
    },
    {
        'key': 'permissions',
        'label': 'Permissions',
        'icon': 'fas fa-shield-alt',
        'component_name': 'PermissionManager',
        'path': '/admin/permissions',
        'description': 'Manage user permissions',
        'section': 'Administration',
        'order': 42,
        'is_active': True
    },
    {
        'key': 'activities',
        'label': 'Activity Log',
        'icon': 'fas fa-history',
        'component_name': 'Activities',
        'path': '/admin/activities',
        'description': 'View system activity log',
        'section': 'Administration',
        'order': 43,
        'is_active': True
    },
    {
        'key': 'statistics',
        'label': 'Statistics',
        'icon': 'fas fa-chart-bar',
        'component_name': 'AdvancedAnalytics',
        'path': '/admin/statistics',
        'description': 'View system statistics',
        'section': 'Administration',
        'order': 44,
        'is_active': True
    },
]

# ============================================================
# SEED FUNCTION
# ============================================================

def seed_components(force=False):
    """
    Seed default components into the database.
    
    Args:
        force: If True, will delete existing components and re-seed.
               If False, will only add missing components.
    """
    from models import db, DashboardComponent
    from sqlalchemy.exc import SQLAlchemyError
    
    try:
        # Check if components already exist
        existing_count = DashboardComponent.query.count()
        
        if existing_count > 0 and not force:
            print(f" Components already exist ({existing_count} found). Skipping seed.")
            print("   To force re-seed, run: seed_components(force=True)")
            return False
        
        if force:
            print("🗑️ Force mode enabled. Deleting existing components...")
            DashboardComponent.query.delete()
            db.session.commit()
            print("  Existing components deleted.")
        
        print(f"📝 Seeding {len(DEFAULT_COMPONENTS)} default components...")
        
        added_count = 0
        for comp_data in DEFAULT_COMPONENTS:
            # Check if component already exists (by key)
            existing = DashboardComponent.query.filter_by(key=comp_data['key']).first()
            
            if existing and not force:
                print(f"   Already exists: {comp_data['key']}")
                continue
            
            if existing and force:
                # Update existing component
                for key, value in comp_data.items():
                    setattr(existing, key, value)
                db.session.add(existing)
                print(f"  🔄 Updated: {comp_data['key']}")
            else:
                # Create new component
                component = DashboardComponent(**comp_data)
                db.session.add(component)
                print(f"    Added: {comp_data['key']}")
            
            added_count += 1
        
        db.session.commit()
        print(f"  Successfully seeded {added_count} components!")
        return True
        
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"  Database error during seeding: {e}")
        raise
    except Exception as e:
        db.session.rollback()
        print(f"  Error during seeding: {e}")
        raise