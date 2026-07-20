
from app import app
from models import db, DashboardComponent

with app.app_context():
    # Update visibility for all components
    updates = {
        'partner-links': 'partner',
        'partner-analytics': 'partner',
        'partner-dashboard': 'partner',
        'tour-calendar': 'tour_manager',
        'tour-payments': 'tour_manager',
        'tour-reports': 'tour_manager',
        'tour-staff': 'tour_manager',
        'tour-packages': 'tour_manager',
        'tours': 'tour_manager',
        'bookings': 'tour_manager',
        'users': 'admin',
        'permissions': 'super_admin',
        'roles': 'super_admin',
        'activities': 'admin',
        'partners': 'admin',
        'overview': 'all',
        'products': 'all',
        'blog': 'all',
        'jobs': 'all',
        'outlets': 'all',
        'statistics': 'all',
        'contacts': 'all',
        'newsletter': 'all',
        'profile': 'all'
    }
    
    for key, visibility in updates.items():
        comp = DashboardComponent.query.filter_by(key=key).first()
        if comp:
            comp.visibility = visibility
            print(f'✅ Updated {key} -> {visibility}')
    
    db.session.commit()
    print('✅ All components updated!')
