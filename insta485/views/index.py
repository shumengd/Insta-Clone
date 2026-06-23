"""
Insta485 index (main) view.

URLs include:
/
"""
import flask
import arrow


import insta485


@insta485.app.route('/', methods=["GET"])
def show_index():
    """Display / route."""
    # # Connect to database
    # connection = insta485.model.get_db()

    # # Query database
    # logname = flask.session.get("logname")
    # if logname is None:
    #     return flask.redirect("/accounts/login/")

    # post_list = connection.execute(
    #     """
    #     SELECT postid, owner, filename, created
    #     FROM posts
    #     WHERE owner = ?
    #         OR owner IN (
    #             SELECT followee
    #             FROM following
    #             WHERE follower = ?
    #         )
    #     ORDER BY postid DESC
    #     """,
    #     (logname, logname),
    # ).fetchall()  # find all posts

    # posts = [post_info(connection, item, logname) for item in post_list]

    # # Add database info to context
    # context = {"logname": logname, "posts": posts}
    # return flask.render_template("index.html", **context)
    if "logname" not in flask.session:
        return flask.redirect("/accounts/login/")
    return flask.render_template("index.html",
                                 logname=flask.session["logname"])


def post_info(connection, item, logname):
    """Get information for the post."""
    postid = item["postid"]
    owner = item["owner"]

    this_owner = connection.execute(
        """
        SELECT filename
        FROM users
        WHERE username = ?
        """,
        (owner,),
    ).fetchone()  # as only one profile picture file for this owner

    owner_img = this_owner["filename"] if this_owner else ""

    # like
    my_like = connection.execute(
        """
        SELECT  1
        FROM likes
        WHERE postid = ? AND owner = ?
        """,
        (postid, logname)

    ).fetchone()
    if_like_this = my_like is not None

    # total likes count
    like_count = connection.execute(
        """
        SELECT COUNT(*) AS num_likes
        FROM likes
        WHERE postid = ?
        """,
        (postid,),
    ).fetchone()["num_likes"]

    all_comments = connection.execute(
        """
        SELECT commentid, owner, text
        FROM comments
        WHERE postid = ?
        ORDER BY commentid ASC
        """,
        (postid,),
    ).fetchall()

    comments_list = []
    for co in all_comments:
        comments_list.append(
            {
                "commentid": co["commentid"],
                "owner": co["owner"],
                "text": co["text"],
            }
        )

    timestamp = arrow.get(item["created"]).humanize()

    return {
        "postid": postid,
        "owner": owner,
        "owner_img_url": f"/uploads/{owner_img}",
        "img_url": f"/uploads/{item['filename']}",
        "timestamp": timestamp,
        "likes": like_count,
        "logname_likes_this": if_like_this,
        "comments": comments_list,
    }
