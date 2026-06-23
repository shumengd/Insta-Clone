"""REST API for posts."""
import flask
from werkzeug.exceptions import HTTPException
import insta485


@insta485.app.errorhandler(HTTPException)
def handle_api_exceptions(err):
    """Return JSON errors for /api/v1/* routes."""
    if flask.request.path.startswith("/api/v1/"):
        response = flask.jsonify(
            # e.g., "Forbidden", "Not Found", "Bad Request"
            message=err.name,
            # e.g., 403, 404, 400
            status_code=err.code,
        )
        response.status_code = err.code
        return response
    # Not an API request -> use Flask's default HTML error pages
    return err


@insta485.app.route('/api/v1/', methods=["GET"])
def get_api_resources():
    """Return available API resources."""
    context = {
        "comments": "/api/v1/comments/",
        "likes": "/api/v1/likes/",
        "posts": "/api/v1/posts/",
        "url": "/api/v1/"
    }
    return flask.jsonify(**context)


def check_cookie_and_auth():
    """Check both session cookie and HTTP Basic Auth for all API routes."""
    if "logname" in flask.session:
        return flask.session["logname"]

    auth = flask.request.authorization
    if auth is not None:
        username = auth.get('username')
        password = auth.get('password')

        connection = insta485.model.get_db()
        row = connection.execute(
            """SELECT password FROM users WHERE username = ?""",
            (username,),
        ).fetchone()

        # check whether usename exits
        if row is not None:
            if insta485.model.check_password(password, row["password"]):
                return username

    flask.abort(403)


@insta485.app.route("/api/v1/posts/", methods=["GET"])
def get_posts():
    """Return 10 newest posts."""
    logname = check_cookie_and_auth()
    connection = insta485.model.get_db()

    # read parameters in URL
    size = flask.request.args.get("size", default=10, type=int)
    page = flask.request.args.get("page", default=0, type=int)
    postid_lte = flask.request.args.get("postid_lte", type=int)

    if size <= 0 or page < 0:
        flask.abort(400)

    # if no specified upper limit, start from the latest post by default
    if postid_lte is None:
        row = connection.execute(
            """
            SELECT MAX(postid) AS maxid FROM posts
            """,
        ).fetchone()
        postid_lte = row["maxid"]

    # picking posts start from the selected page
    # Skip the first few results
    offset = page * size

    # check posts
    posts = connection.execute(
        """
        SELECT postid
        FROM posts
        WHERE postid <= ?
          AND (
              owner = ?
              OR owner IN (
                  SELECT followee
                  FROM following
                  WHERE follower = ?
              )
          )
        ORDER BY postid DESC
        LIMIT ? OFFSET ?
        """,
        (postid_lte, logname, logname, size, offset),
    ).fetchall()

    results = []
    for post in posts:
        results.append({
            "postid": post["postid"],
            "url": f"/api/v1/posts/{post['postid']}/",
        })

    if len(results) < size:
        next_url = ""
    else:
        next_url = (
            f"/api/v1/posts/?size={size}"
            f"&page={page + 1}"
            f"&postid_lte={postid_lte}"
        )

    url = flask.request.full_path
    if url.endswith("?"):
        url = url[:-1]

    return flask.jsonify({
        "next": next_url,
        "results": results,
        "url": url,
    })


@insta485.app.route('/api/v1/posts/<int:postid_url_slug>/')
def get_postid(postid_url_slug):
    """Return post on postid.

    Example:
    {
      "created": "2017-09-28 04:33:28",
      "imgUrl": "/uploads/122a7d27ca1d7420a1072f695d9290fad4501a41.jpg",
      "owner": "awdeorio",
      "ownerImgUrl": "/uploads/e1a7c5c32973862ee15173b0259e3efdb6a391af.jpg",
      "ownerShowUrl": "/users/awdeorio/",
      "postShowUrl": "/posts/1/",
      "postid": 1,
      "url": "/api/v1/posts/1/"
    }
    """
    #  Auth required for all API routes except /api/v1/
    logname = check_cookie_and_auth()  # your existing function

    # Fetch the post + owner info
    connection = insta485.model.get_db()

    post_row = connection.execute(
        """
        SELECT
            p.postid,
            p.filename AS post_filename,
            p.created,
            p.owner AS owner,
            u.filename AS owner_img_filename
        FROM posts AS p
        JOIN users AS u
          ON p.owner = u.username
        WHERE p.postid = ?
        """,
        (postid_url_slug,),
    ).fetchone()

    # Out of range -> 404
    if post_row is None:
        flask.abort(404)

    # access control:
    # Only allow if the post is by logname or someone logname follows.
    allowed = connection.execute(
        """
        SELECT 1
        FROM posts AS p
        WHERE p.postid = ?
          AND (
            p.owner = ?
            OR p.owner IN (
              SELECT followee
              FROM following
              WHERE follower = ?
            )
          )
        """,
        (postid_url_slug, logname, logname),
    ).fetchone()
    if allowed is None:
        flask.abort(403)

    # Comments list
    comment_rows = connection.execute(
        """
        SELECT commentid, owner, text
        FROM comments
        WHERE postid = ?
        ORDER BY commentid ASC
        """,
        (postid_url_slug,),
    ).fetchall()

    comments = []
    for c in comment_rows:
        comments.append(
            {
                "commentid": c["commentid"],
                "lognameOwnsThis": (c["owner"] == logname),
                "owner": c["owner"],
                "ownerShowUrl": f"/users/{c['owner']}/",
                "text": c["text"],
                "url": f"/api/v1/comments/{c['commentid']}/",
            }
        )

    # Likes object
    num_likes = connection.execute(
        "SELECT COUNT(*) AS n FROM likes WHERE postid = ?",
        (postid_url_slug,),
    ).fetchone()["n"]

    like_row = connection.execute(
        """
        SELECT likeid
        FROM likes
        WHERE postid = ? AND owner = ?
        """,
        (postid_url_slug, logname),
    ).fetchone()

    logname_likes_this = like_row is not None
    like_url = (f"/api/v1/likes/{like_row['likeid']}/"
                if logname_likes_this else None)

    likes = {
        "lognameLikesThis": logname_likes_this,
        "numLikes": num_likes,
        "url": like_url,
    }

    # Assemble response
    context = {
        "comments": comments,
        "comments_url": f"/api/v1/comments/?postid={postid_url_slug}",
        "created": post_row["created"],  # keep DB timestamp (not "x mins ago")
        "imgUrl": f"/uploads/{post_row['post_filename']}",
        "likes": likes,
        "owner": post_row["owner"],
        "ownerImgUrl": f"/uploads/{post_row['owner_img_filename']}",
        "ownerShowUrl": f"/users/{post_row['owner']}/",
        "postShowUrl": f"/posts/{postid_url_slug}/",
        "postid": postid_url_slug,
        "url": flask.request.path,
    }
    return flask.jsonify(**context)
