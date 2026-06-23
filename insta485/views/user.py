"""Views for user in Insta485."""
import os
import pathlib
import flask
import arrow
import insta485


@insta485.app.route('/uploads/<filename>', methods=["GET"])
def show_uploaded_file(filename):
    """Show an uploaded file to the logged-in user."""
    if 'logname' not in flask.session:
        flask.abort(403)

    # check whether file exits or not
    upload_dir = insta485.app.config['UPLOAD_FOLDER']
    if filename == insta485.app.config["DEFAULT_AVATAR_FILENAME"]:
        static_dir = pathlib.Path(insta485.app.static_folder) / "assets"
        return flask.send_from_directory(static_dir, filename)

    filepath = os.path.join(upload_dir, filename)

    if not os.path.exists(filepath):
        flask.abort(404)

    return flask.send_from_directory(upload_dir, filename)

# search table, relationship, pass data to template


@insta485.app.route('/users/<user_url_slug>/', methods=["GET"])
def show_users_page(user_url_slug):
    """Render a user's profile page."""
    # connect database
    connection = insta485.model.get_db()
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # if "logname" not in flask.session:
    #    return flask.redirect(flask.url_for("show_login"))

    user = connection.execute(
        """
        SELECT username, fullname, filename
        FROM users
        WHERE username = ?
        """,
        (user_url_slug,),
    ).fetchone()

    if user is None:
        flask.abort(404)

    # relationships
    relationship = ""
    # following relationship
    if logname is not None and logname != user_url_slug:
        following = connection.execute(
            """
            SELECT 1
            FROM following
            WHERE follower =? AND followee =?
            """,
            (logname, user_url_slug),
        ).fetchone()

        relationship = "following" if following else "not following"

    # counts
    num_posts = connection.execute(
        """
        SELECT COUNT(*) AS num_posts
        FROM posts
        WHERE owner = ?
        """,
        (user_url_slug,)
    ).fetchone()["num_posts"]
    # 'fetchone' returns a row, to get the number, use'[]'

    num_followers = connection.execute(
        """
        SELECT COUNT(*) AS num_followers
        FROM following
        WHERE followee = ?
        """,
        (user_url_slug,)
    ).fetchone()["num_followers"]

    num_following = connection.execute(
        """
        SELECT COUNT(*) AS num_following
        FROM following
        WHERE follower = ?
        """,
        (user_url_slug,)
    ).fetchone()["num_following"]

    posts = connection.execute(
        """
        SELECT postid, filename
        FROM posts
        WHERE owner = ?
        ORDER BY postid DESC
        """,
        (user_url_slug,)
    ).fetchall()

    context = {
        "logname": logname,
        "username": user["username"],
        "fullname": user["fullname"],
        "relationship": relationship,
        "num_posts": num_posts,
        "num_followers": num_followers,
        "num_following": num_following,
        "posts": posts,
    }

    return flask.render_template("user.html", **context)


@insta485.app.route('/users/<user_url_slug>/followers/', methods=["GET"])
def show_followers(user_url_slug):
    """Render the followers page for a given user."""
    connection = insta485.model.get_db()
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # user_url_slug that does not exist in the database, then abort(404)
    user = connection.execute(
        """
        SELECT 1
        FROM users
        WHERE username = ?

        """,
        (user_url_slug,),
    ).fetchone()

    if user is None:
        flask.abort(404)

    # followers and relationship
    followers = connection.execute(
        """
        SELECT users.username, users.filename,
        CASE
            WHEN ? IS NULL THEN ''
            WHEN users.username = ? THEN ''
            WHEN EXISTS (
                SELECT 1
                FROM following
                WHERE following.follower = ?
                    AND following.followee = users.username
            ) THEN 'following'
            ELSE 'not following'
        END AS relationship
        FROM following
        JOIN users
            ON users.username = following.follower
        WHERE following.followee = ?
        ORDER BY users.username ASC
        """,
        (logname, logname, logname, user_url_slug),
    ).fetchall()

    context = {
        "logname": logname,
        "username": user_url_slug,
        "followers": followers,
    }

    return flask.render_template("followers.html", **context)


@insta485.app.route('/users/<user_url_slug>/following/')
def show_following(user_url_slug):
    """Render the following page for a given user."""
    connection = insta485.model.get_db()
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    this_user = connection.execute(
        "SELECT username FROM users WHERE username = ?",
        (user_url_slug,),

    ).fetchone()
    if this_user is None:
        flask.abort(404)

    # check user_url_slug follow whom
    following = connection.execute(
        """
        SELECT username, filename,
            CASE
                WHEN ? IS NULL THEN ''
                WHEN username = ? THEN ''
                WHEN EXISTS (
                    SELECT 1
                    FROM following
                    WHERE follower = ? AND followee = username
                ) THEN 'following'
                ELSE 'not following'
                END as relationship
        FROM following
        JOIN users
            ON following.followee == users.username
        WHERE follower = ?
        ORDER BY username ASC
        """,
        (logname, logname, logname, user_url_slug),
    ).fetchall()

    context = {
        "logname": logname,
        "username": user_url_slug,
        "following": following,
    }
    return flask.render_template("following.html", **context)


@insta485.app.route("/posts/<int:postid_url_slug>/")
def show_post(postid_url_slug):
    """Render a post page."""
    connection = insta485.model.get_db()
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    post = connection.execute(
        """
        SELECT  postid, owner, filename, created
        FROM posts
        WHERE postid = ?
        """,
        (postid_url_slug,),
    ).fetchone()
    if post is None:
        flask.abort(404)

    timestamp = arrow.get(post["created"]).humanize()

    # profile picture
    owner = connection.execute(
        """
        SELECT filename
        FROM users
        WHERE username = ?
        """,
        (post["owner"],),
    ).fetchone()

    # like
    like_count = connection.execute(
        """
        SELECT COUNT(*) AS like_count
        FROM likes
        WHERE postid = ?
        """,
        (postid_url_slug,),
    ).fetchone()

    # whether logname liked
    like_sig = None
    if logname is not None:
        like_sig = connection.execute(
            """
            SELECT 1
            from likes
            WHERE postid = ? and owner = ?
            """,
            (postid_url_slug, logname,),
        ).fetchone()
    logname_like = like_sig is not None

    comments = connection.execute(
        """
        SELECT commentid, owner, text
        FROM comments
        WHERE postid = ?
        ORDER BY commentid ASC
        """,
        (postid_url_slug,),
    ).fetchall()

    context = {
        "logname": logname,
        "post": post,
        "timestamp": timestamp,
        "owner_img_filename": owner["filename"] if owner else None,
        "like_count": like_count["like_count"],
        "logname_likes_this": logname_like,
        "comments": comments,
    }
    return flask.render_template("post.html", **context)


@insta485.app.route("/explore/")
def show_explore():
    """Render the explore page."""
    connection = insta485.model.get_db()
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    not_following = connection.execute(
        """
        SELECT username, filename
        FROM users
        WHERE username != ?
            AND username not in (
            SELECT followee
            FROM following
            WHERE follower = ?
            )
            ORDER BY username ASC
        """,
        (logname, logname),
    ).fetchall()

    context = {
        "logname": logname,
        "not_following": not_following
    }

    return flask.render_template("explore.html", **context)
