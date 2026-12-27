// Run in the MongoDB shell after the demo has saved a run.
// Database name: voice_ai_agent

// One saved transcript document (also included as data/mongo_saved_document.json):
db.call_transcripts.findOne({ call_id: "case-6" });
db.extracted_json.findOne({ call_id: "case-4" });

// Find every case sent to a human, including urgent and unclear cases:
db.call_transcripts.find(
  { human_review: true },
  { _id: 0, call_id: 1, visit_id: 1, decision: 1, reason: 1, human_review: 1 }
).pretty();

// The decision-log collection supports the same audit query:
db.agent_decision_logs.find({ human_review: true }).pretty();
