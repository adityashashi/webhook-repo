from flask import Flask, request, jsonify
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()
app = Flask(__name__)

client = MongoClient(os.getenv("MONGO_URI"))
db = client.github_webhooks
collection = db.events

@app.route("/webhook", methods=["POST"])
def webhook():
    payload = request.json
    event = request.headers.get("X-GitHub-Event")
    data = None

    if event == "push":
        data = {
            "request_id": payload["after"],
            "author": payload["pusher"]["name"],
            "action": "PUSH",
            "from_branch": payload["ref"].replace("refs/heads/", ""),
            "to_branch": payload["ref"].replace("refs/heads/", ""),
            "timestamp": payload["head_commit"]["timestamp"]
        }

    elif event == "pull_request":
        pr = payload["pull_request"]
        if payload["action"] == "opened":
            data = {
                "request_id": pr["id"],
                "author": pr["user"]["login"],
                "action": "PULL_REQUEST",
                "from_branch": pr["head"]["ref"],
                "to_branch": pr["base"]["ref"],
                "timestamp": pr["created_at"]
            }
        elif payload["action"] == "closed" and pr["merged"]:
            data = {
                "request_id": pr["id"],
                "author": pr["merged_by"]["login"],
                "action": "MERGE",
                "from_branch": pr["head"]["ref"],
                "to_branch": pr["base"]["ref"],
                "timestamp": pr["merged_at"]
            }

    if data:
        collection.insert_one(data)
        return jsonify({"status": "stored"}), 200

    return jsonify({"status": "ignored"}), 200

@app.route("/events", methods=["GET"])
def events():
    data = list(collection.find({}, {"_id": 0}).sort("timestamp", -1).limit(20))
    return jsonify(data)

if __name__ == "__main__":
    app.run(port=5000)
