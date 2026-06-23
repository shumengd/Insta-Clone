"""Views, one for each Insta485 page."""
from insta485.views.index import show_index
from insta485.views.user import (
    show_uploaded_file,
    show_users_page,
    show_post,
    show_explore,
    show_followers,
    show_following,
)
from insta485.views.accounts import (
    show_login,
    show_create,
    show_delete,
    show_edit,
    show_password,
    auth,
)
from insta485.views.post import update_likes, comments_post, posts_post
