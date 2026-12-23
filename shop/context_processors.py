from django.contrib.auth import get_user_model


def store_header(request):
    display_name = ''
    if request.user.is_authenticated:
        display_name = request.user.get_full_name().strip() or request.user.get_username()

    return {
        'registered_user_count': get_user_model().objects.count(),
        'account_display_name': display_name,
    }
