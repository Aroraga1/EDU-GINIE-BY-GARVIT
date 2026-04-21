"""Profile routes for user profile management"""
from flask import Blueprint, request, jsonify, session
from bson import ObjectId
from datetime import datetime
from ..extensions import mongo
from ..utils.json_utils import serialize_doc
from ..services.streak_service import track_daily_visit, get_streak_info, get_activity_calendar

profile_bp = Blueprint('profile', __name__)


@profile_bp.route('/profile/create', methods=['POST', 'OPTIONS'])
def create_profile():
    """Create or update user profile"""
    if request.method == 'OPTIONS':
        return '', 200
    
    # Check if user is logged in
    if 'user_id' not in session:
        print(f"Profile create: No user_id in session. Session keys: {list(session.keys())}")
        return jsonify({'success': False, 'message': 'Unauthorized. Please log in first.'}), 401
    
    try:
        data = request.get_json() or {}
        user_id = session.get('user_id')
        
        print(f"Profile create: Received data keys: {list(data.keys())}")
        print(f"Profile create: User ID from session: {user_id}")
        
        # Parse user_id to ObjectId
        try:
            user_object_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        except Exception as oid_error:
            print(f"Profile create: Error parsing ObjectId: {oid_error}")
            return jsonify({
                'success': False,
                'message': 'Invalid user session. Please log in again.'
            }), 401
        
        # Validate required fields
        bio = (data.get('bio') or '').strip()
        interests = data.get('interests', [])
        learning_goals = (data.get('learningGoals') or '').strip()
        preferred_learning_style = (data.get('preferredLearningStyle') or '').strip() or 'Visual'
        difficulty_level = (data.get('difficultyLevel') or '').strip() or 'Intermediate'
        time_commitment = (data.get('timeCommitment') or '').strip() or '1-2 hours/day'
        
        # Validation error messages
        if not bio:
            return jsonify({
                'success': False,
                'message': 'About You section is required. Please tell us about yourself.'
            }), 400
        
        if len(bio) < 10:
            return jsonify({
                'success': False,
                'message': 'About You must be at least 10 characters long.'
            }), 400
        
        if not interests:
            return jsonify({
                'success': False,
                'message': 'Interests are required. Please enter at least one interest.'
            }), 400
        
        # Parse interests if it's a list
        if isinstance(interests, str):
            interests = [i.strip() for i in interests.split(',') if i.strip()]
        
        if not isinstance(interests, list) or len(interests) == 0:
            return jsonify({
                'success': False,
                'message': 'Please enter valid interests separated by commas.'
            }), 400
        
        # Validate each interest
        for interest in interests:
            if not isinstance(interest, str) or len(interest) < 2:
                return jsonify({
                    'success': False,
                    'message': 'Each interest must be at least 2 characters long.'
                }), 400
        
        # Validate learning style and difficulty level
        valid_learning_styles = ['Visual', 'Auditory', 'Kinesthetic', 'Reading/Writing']
        if preferred_learning_style not in valid_learning_styles:
            return jsonify({
                'success': False,
                'message': f'Invalid learning style. Must be one of: {", ".join(valid_learning_styles)}'
            }), 400
        
        valid_difficulty_levels = ['Beginner', 'Intermediate', 'Advanced']
        if difficulty_level not in valid_difficulty_levels:
            return jsonify({
                'success': False,
                'message': f'Invalid difficulty level. Must be one of: {", ".join(valid_difficulty_levels)}'
            }), 400
        
        # Prepare profile data
        profile_data = {
            'bio': bio,
            'interests': interests,
            'learning_goals': learning_goals,
            'preferred_learning_style': preferred_learning_style,
            'difficulty_level': difficulty_level,
            'time_commitment': time_commitment,
            'total_progress': data.get('totalProgress', 0),
            'current_streak': data.get('currentStreak', 0),
            'longest_streak': data.get('longestStreak', 0),
            'total_badges': data.get('totalBadges', 0),
            'updated_at': datetime.utcnow()
        }
        
        # Check if profile already exists
        existing_profile = mongo.db.profiles.find_one({'user_id': user_object_id})
        
        if existing_profile:
            # Update existing profile
            result = mongo.db.profiles.update_one(
                {'user_id': user_object_id},
                {'$set': profile_data}
            )
            
            if result.matched_count == 0:
                return jsonify({
                    'success': False,
                    'message': 'Profile not found. Please try again.'
                }), 404
            
            message = 'Profile updated successfully'
            print(f"Profile create: Updated profile for user: {user_id}")
        else:
            # Create new profile
            profile_data['user_id'] = user_object_id
            profile_data['created_at'] = datetime.utcnow()
            
            try:
                result = mongo.db.profiles.insert_one(profile_data)
                message = 'Profile created successfully'
                print(f"Profile create: Created new profile with ID: {result.inserted_id}")
            except Exception as insert_error:
                print(f"Profile create: Error inserting profile: {insert_error}")
                return jsonify({
                    'success': False,
                    'message': 'Failed to save profile. Please try again.'
                }), 500
        
        # Get the profile to return
        updated_profile = mongo.db.profiles.find_one({'user_id': user_object_id})
        profile_to_return = serialize_doc(updated_profile) if updated_profile else profile_data
        
        return jsonify({
            'success': True,
            'message': message,
            'profile': profile_to_return
        })
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error creating profile: {type(e).__name__}: {e}")
        print(f"Error traceback:\n{error_trace}")
        return jsonify({
            'success': False,
            'message': 'Failed to create profile. Please try again.'
        }), 500
        error_trace = traceback.format_exc()
        print(f"Error creating profile: {type(e).__name__}: {e}")
        print(f"Error traceback:\n{error_trace}")
        return jsonify({
            'success': False,
            'message': f'Failed to create profile: {str(e)}',
            'error_type': type(e).__name__
        }), 500


@profile_bp.route('/profile/get', methods=['POST', 'OPTIONS'])
def get_profile():
    """Get user profile - POST only for API calls"""
    if request.method == 'OPTIONS':
        return '', 200
    
    # Check if user is logged in
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    user_id = session.get('user_id')
    
    try:
        user_object_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        
        # Get profile
        profile = mongo.db.profiles.find_one({'user_id': user_object_id})
        
        if not profile:
            return jsonify({
                'success': False,
                'message': 'Profile not found'
            }), 404
        
        # Serialize profile (converts ObjectId to string)
        profile_serialized = serialize_doc(profile)
        
        return jsonify({
            'success': True,
            'profile': profile_serialized
        })
        
    except Exception as e:
        print(f"Error getting profile: {e}")
        return jsonify({
            'success': False,
            'message': f'Failed to get profile: {str(e)}'
        }), 500


@profile_bp.route('/profile/track-visit', methods=['POST', 'OPTIONS'])
def track_visit():
    """Track user's daily visit and update streak"""
    if request.method == 'OPTIONS':
        return '', 200
    
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    user_id = session.get('user_id')
    
    try:
        streak_data = track_daily_visit(user_id)
        
        return jsonify({
            'success': True,
            'streak': streak_data
        })
        
    except Exception as e:
        print(f"Error tracking visit: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Failed to track visit: {str(e)}'
        }), 500


@profile_bp.route('/profile/streak-info', methods=['GET', 'POST', 'OPTIONS'])
def get_streak_information():
    """Get streak information without updating it"""
    if request.method == 'OPTIONS':
        return '', 200
    
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    user_id = session.get('user_id')
    
    try:
        streak_info = get_streak_info(user_id)
        
        return jsonify({
            'success': True,
            'streak': streak_info
        })
        
    except Exception as e:
        print(f"Error getting streak info: {e}")
        return jsonify({
            'success': False,
            'message': f'Failed to get streak info: {str(e)}'
        }), 500


@profile_bp.route('/profile/activity-calendar', methods=['GET', 'POST', 'OPTIONS'])
def get_activity_calendar_data():
    """Get activity calendar data with all active dates"""
    if request.method == 'OPTIONS':
        return '', 200
    
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    user_id = session.get('user_id')
    data = request.get_json() or {}
    
    try:
        # Optional: filter by year and month
        year = data.get('year')
        month = data.get('month')
        
        calendar_data = get_activity_calendar(user_id, year=year, month=month)
        
        return jsonify({
            'success': True,
            'calendar': calendar_data
        })
        
    except Exception as e:
        print(f"Error getting activity calendar: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Failed to get activity calendar: {str(e)}'
        }), 500

