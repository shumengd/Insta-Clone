"""Views for POST actions in Insta485."""
import pathlib
import uuid
import hashlib
import flask
from flask import abort, redirect

import insta485

LOGGER = flask.logging.create_logger(insta485.app)
DEFAULT_AVATAR_FILENAME = insta485.app.config["DEFAULT_AVATAR_FILENAME"]


@insta485.app.route("/likes/", methods=["POST"])
def update_likes():
    """Handle POST request to like or unlike a post."""
    # Update the database: like or unlike
    operation = flask.request.form.get("operation")
    postid = flask.request.form.get("postid")
    target = flask.request.args.get("target", "/")
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # if logname is None:
    #     abort(403)

    LOGGER.debug("operation = %s", flask.request.form["operation"])
    LOGGER.debug("postid = %s", flask.request.form["postid"])

    connection = insta485.model.get_db()
    cur = connection.cursor()
    cur.execute(
        """
        SELECT * FROM likes
        WHERE postid=?
        AND owner=?
        """,
        (postid, logname)
    )
    existing_like = cur.fetchone()

    if operation == "like":
        if existing_like:
            abort(409)
        cur.execute(
            """
            INSERT INTO likes (postid, owner)
            VALUES (?, ?)
            """,
            (postid, logname)
        )
    elif operation == "unlike":
        if not existing_like:
            abort(409)

        cur.execute(
            """
            DELETE FROM likes
            WHERE postid=?
            AND owner=?
            """,
            (postid, logname)
        )
    else:
        abort(400)
    # Redirect the client with flask.redirect()
    connection.commit()
    return redirect(target)
    # PITFALL: Do not call render_template()


@insta485.app.route("/comments/", methods=["POST"])
def comments_post():
    """Handle POST request to create or delete a comment."""
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # if logname is None:
    #     abort(403)

    # read info in <form> from html
    operation = flask.request.form.get("operation")
    postid = flask.request.form.get("postid")
    commentid = flask.request.form.get("commentid")
    target = flask.request.args.get("target", "/")

    text = flask.request.form.get("text")

    connection = insta485.model.get_db()

    if operation == "create":
        if text is None or text.strip() == "":
            flask.abort(400)

        # handle database
        connection.execute(
            """
            INSERT INTO comments (owner, postid, text)
            VALUES (?,?,?)
            """,
            (logname, postid, text)
        )
    elif operation == "delete":
        cmt = connection.execute(
            """
            SELECT owner
            FROM comments
            WHERE commentid=?
            """,
            (commentid,)
        ).fetchone()

        if cmt is None:
            flask.abort(404)
        if cmt["owner"] != logname:
            flask.abort(403)

        connection.execute(
            """
            DELETE FROM comments
            WHERE commentid=?
            """,
            (commentid,)
        )
    connection.commit()
    return flask.redirect(target)


@insta485.app.route("/posts/", methods=["POST"])
def posts_post():
    """Handle POST request to create or delete a post."""
    logname = flask.session.get("logname")
    # if logname is None and
    # flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # if logname is None:
    #     abort(403)

    operation = flask.request.form.get("operation")
    postid = flask.request.form.get("postid")
    # use 'args' to get the parameter after "?"
    target = flask.request.args.get("target")

    if target is None:
        target = f"/users/{logname}/"

    connection = insta485.model.get_db()

    if operation == "create":
        fileobj = flask.request.files.get("file")
        # empty file
        if fileobj is None or fileobj.filename == "":
            flask.abort(400)

        filename = fileobj.filename

        stem = uuid.uuid4().hex
        suffix = pathlib.Path(filename).suffix.lower()
        uuid_basename = f"{stem}{suffix}"

        # Save to disk
        path = insta485.app.config["UPLOAD_FOLDER"] / uuid_basename
        fileobj.save(path)

        # store the unique name into database
        connection.execute(
            """
            INSERT INTO posts (owner,filename)
            VALUES (?, ?)
            """,
            (logname, uuid_basename)
        )

    # return the first row in results, "fetchone"
    elif operation == "delete":
        post = connection.execute(
            """
            SELECT owner, filename
            FROM posts
            WHERE postid=?
            """,
            (postid,)
        ).fetchone()

        if post is None:
            abort(404)

        if post["owner"] != logname:
            abort(403)

        # delete image files for postid on disk (from filesystem)
        # spliced path
        file_path = insta485.app.config["UPLOAD_FOLDER"] / post["filename"]
        file_path.unlink()

        # delete everything in the database
        # connection.execute(
        #     "DELETE FROM comments WHERE postid = ?",
        #     (postid,)
        # )

        # connection.execute(
        #     "DELETE FROM likes WHERE postid = ?",
        #     (postid,)
        # )

        connection.execute(
            """
            DELETE FROM posts
            WHERE postid = ?
            """,
            (postid,)
        )

    connection.commit()
    return flask.redirect(target)


@insta485.app.route("/following/", methods=["POST"])
def following_post():
    """Handle POST request to follow or unfollow a user."""
    logname = flask.session.get("logname")
    # if logname is None and flask.current_app.config.get("TESTING"):
    #     logname = "awdeorio"

    # if logname is None:
    #     abort(403)

    operation = flask.request.form.get("operation")
    username = flask.request.form.get("username")
    target = flask.request.args.get("target", "/")

    if operation is None or username is None:
        abort(400)

    connection = insta485.model.get_db()

    existing = connection.execute(
        """
        SELECT 1
        FROM following
        WHERE follower = ? AND followee = ?
        """,
        (logname, username,),
    ).fetchone()

    if operation == "follow":
        if existing:
            abort(409)
        connection.execute(
            """
            INSERT INTO following(follower, followee)
            Values (?, ?)
            """,
            (logname, username,),
        )
    elif operation == "unfollow":
        if existing is None:
            abort(409)
        connection.execute(
            """
            DELETE FROM following
            WHERE follower = ? AND followee = ?
            """,
            (logname, username,),
        )

    # you should handle this case. If operation is neither
    # "follow" nor "unfollow",
    # you should abort(400) for a Bad Request.
    else:
        abort(400)
    connection.commit()
    return flask.redirect(target)


@insta485.app.route("/accounts/logout/", methods=["POST"])
def logout():
    """Redirect to the login page after clearing the session."""
    flask.session.clear()
    return flask.redirect("/accounts/login/")

# helper fxn for POST /accounts/?target=URL
# offered by spec


def save_upload_file(fileobj):
    """Save an uploaded file to the configured upload folder."""
    # return uuid
    if fileobj is None or fileobj.filename == "":
        return None

    stem = uuid.uuid4().hex
    suffix = pathlib.Path(fileobj.filename).suffix.lower()
    uuid_basename = f"{stem}{suffix}"
    path = insta485.app.config["UPLOAD_FOLDER"] / uuid_basename
    fileobj.save(path)
    return uuid_basename


def password_db_string(password: str) -> str:
    """Return a hashed password string for storage in the database."""
    # generate password string: sha512$salt$hash
    algorithm = "sha512"
    salt = uuid.uuid4().hex
    hash_obj = hashlib.new(algorithm)
    hash_obj.update((salt + password).encode("utf-8"))
    password_hash = hash_obj.hexdigest()
    return "$".join([algorithm, salt, password_hash])


def verify_password(password: str, password_db: str) -> bool:
    """Verify whether passwords match."""
    try:
        algorithm, salt, stored_hash = password_db.split("$")
    except ValueError:
        return False
    hash_obj = hashlib.new(algorithm)
    hash_obj.update((salt + password).encode("utf-8"))
    return hash_obj.hexdigest() == stored_hash


@insta485.app.route("/accounts/", methods=["POST"])
def accounts_post():
    """Handle POST request for user account operations."""
    operation = flask.request.form.get("operation")
    target = flask.request.args.get("target", "/")
    connection = insta485.model.get_db()

    if operation == "login":
        accounts_login(connection)

    elif operation == "create":
        accounts_create(connection)

    elif operation == "delete":
        accounts_delete(connection)

    elif operation == "edit_account":
        accounts_edit(connection)

    elif operation == "update_password":
        accounts_update_password(connection)

    else:
        abort(400)

    return flask.redirect(target)


def accounts_login(connection):
    """Handle login operation."""
    username = flask.request.form.get("username", "")
    password = flask.request.form.get("password", "")

    if username == "" or password == "":
        abort(400)

    row = connection.execute(
        "SELECT password FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    if row is None or not verify_password(password, row["password"]):
        abort(403)

    flask.session["logname"] = username


def accounts_create(connection):
    """Handle create operation."""
    username = flask.request.form.get("username", "")
    password = flask.request.form.get("password", "")
    fullname = flask.request.form.get("fullname", "")
    email = flask.request.form.get("email", "")
    fileobj = flask.request.files.get("file")

    if "" in (username, password, fullname, email):
        abort(400)
    exists = connection.execute(
        "SELECT 1 FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    if exists is not None:
        abort(409)

    icon_filename = save_upload_file(fileobj) or DEFAULT_AVATAR_FILENAME
    pwd_db = password_db_string(password)

    connection.execute(
        """
        INSERT INTO users (username, fullname, email, filename, password)
        VALUES (?, ?, ?, ?, ?)
        """,
        (username, fullname, email, icon_filename, pwd_db),
    )
    connection.commit()
    flask.session["logname"] = username


def accounts_delete(connection):
    """Handle delete operation."""
    logname = flask.session.get("logname")
    if logname is None:
        abort(403)

    # delte all pictures in posts
    posts = connection.execute(
        "SELECT filename FROM posts WHERE owner = ?",
        (logname,),
    ).fetchall()
    for post in posts:
        path = insta485.app.config["UPLOAD_FOLDER"] / post["filename"]
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    # delete profile picture
    user = connection.execute(
        "SELECT filename FROM users WHERE username = ?",
        (logname,),
    ).fetchone()
    if user is not None and user["filename"] != DEFAULT_AVATAR_FILENAME:
        path = insta485.app.config["UPLOAD_FOLDER"] / user["filename"]
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    # delete the user
    connection.execute(
        "DELETE FROM users WHERE username = ?",
        (logname,),
    )
    connection.commit()
    flask.session.clear()


def accounts_edit(connection):
    """Handle edit operation."""
    logname = flask.session.get("logname")
    if logname is None:
        abort(403)

    fullname = flask.request.form.get("fullname", "")
    email = flask.request.form.get("email", "")
    fileobj = flask.request.files.get("file")

    if fullname == "" or email == "":
        abort(400)

    if fileobj is None or fileobj.filename == "":
        # no new profile img
        connection.execute(
            "UPDATE users SET fullname = ?, email = ? WHERE username = ?",
            (fullname, email, logname),
        )
    else:
        # new profile img
        old = connection.execute(
            "SELECT filename FROM users WHERE username = ?",
            (logname,),
        ).fetchone()

        new_filename = save_upload_file(fileobj)

        connection.execute(
            """
            UPDATE users
            SET fullname = ?, email = ?, filename = ?
            WHERE username = ?
            """,
            (fullname, email, new_filename, logname),
        )

        # delete old profile img
        if old is not None and old["filename"] != DEFAULT_AVATAR_FILENAME:
            oldpath = insta485.app.config["UPLOAD_FOLDER"] / \
                old["filename"]
            try:
                oldpath.unlink()
            except FileNotFoundError:
                pass
    connection.commit()


def accounts_update_password(connection):
    """Handle update password operation."""
    logname = flask.session.get("logname")
    if logname is None:
        abort(403)

    password = flask.request.form.get("password", "")
    new_password1 = flask.request.form.get("new_password1", "")
    new_password2 = flask.request.form.get("new_password2", "")

    if "" in (password, new_password1, new_password2):
        abort(400)

    row = connection.execute(
        "SELECT password FROM users WHERE username = ?",
        (logname,),
    ).fetchone()

    if row is None or not verify_password(password, row["password"]):
        abort(403)

    if new_password1 != new_password2:
        abort(401)

    connection.execute(
        "UPDATE users SET password = ? WHERE username = ?",
        (password_db_string(new_password1), logname),
    )
    connection.commit()
