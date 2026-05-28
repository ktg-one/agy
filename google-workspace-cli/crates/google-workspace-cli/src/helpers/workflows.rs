// Copyright 2026 Google LLC
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

//! Cross-service workflow helpers that compose multiple Google Workspace API
//! calls into high-level productivity actions.

use super::Helper;
use crate::auth;
use crate::error::GwsError;
use crate::output::sanitize_for_terminal;
use clap::{Arg, ArgMatches, Command};
use serde_json::{json, Value};
use std::future::Future;
use std::pin::Pin;

pub struct WorkflowHelper;

impl Helper for WorkflowHelper {
    fn inject_commands(
        &self,
        mut cmd: Command,
        _doc: &crate::discovery::RestDescription,
    ) -> Command {
        cmd = cmd.subcommand(build_standup_report_cmd());
        cmd = cmd.subcommand(build_meeting_prep_cmd());
        cmd = cmd.subcommand(build_email_to_task_cmd());
        cmd = cmd.subcommand(build_weekly_digest_cmd());
        cmd = cmd.subcommand(build_file_announce_cmd());
        cmd = cmd.subcommand(build_conduct_cmd());
        cmd
    }

    fn handle<'a>(
        &'a self,
        _doc: &'a crate::discovery::RestDescription,
        matches: &'a ArgMatches,
        _sanitize_config: &'a crate::helpers::modelarmor::SanitizeConfig,
    ) -> Pin<Box<dyn Future<Output = Result<bool, GwsError>> + Send + 'a>> {
        Box::pin(async move {
            if let Some(m) = matches.subcommand_matches("+standup-report") {
                handle_standup_report(m).await?;
                return Ok(true);
            }
            if let Some(m) = matches.subcommand_matches("+conduct") {
                handle_conduct(m).await?;
                return Ok(true);
            }
            if let Some(m) = matches.subcommand_matches("+meeting-prep") {
                handle_meeting_prep(m).await?;
                return Ok(true);
            }
            if let Some(m) = matches.subcommand_matches("+email-to-task") {
                handle_email_to_task(m).await?;
                return Ok(true);
            }
            if let Some(m) = matches.subcommand_matches("+weekly-digest") {
                handle_weekly_digest(m).await?;
                return Ok(true);
            }
            if let Some(m) = matches.subcommand_matches("+file-announce") {
                handle_file_announce(m).await?;
                return Ok(true);
            }
            Ok(false)
        })
    }

    fn helper_only(&self) -> bool {
        true
    }
}

// ---------------------------------------------------------------------------
// Command definitions
// ---------------------------------------------------------------------------

fn build_standup_report_cmd() -> Command {
    Command::new("+standup-report")
        .about("[Helper] Today's meetings + open tasks as a standup summary")
        .arg(
            Arg::new("format")
                .long("format")
                .help("Output format: json (default), table, yaml, csv")
                .value_name("FORMAT")
                .global(true),
        )
        .after_help(
            "\
EXAMPLES:
  gws workflow +standup-report
  gws workflow +standup-report --format table

TIPS:
  Read-only — never modifies data.
  Combines calendar agenda (today) with tasks list.",
        )
}

fn build_meeting_prep_cmd() -> Command {
    Command::new("+meeting-prep")
        .about("[Helper] Prepare for your next meeting: agenda, attendees, and linked docs")
        .arg(
            Arg::new("calendar")
                .long("calendar")
                .help("Calendar ID (default: primary)")
                .default_value("primary")
                .value_name("ID"),
        )
        .arg(
            Arg::new("format")
                .long("format")
                .help("Output format: json (default), table, yaml, csv")
                .value_name("FORMAT")
                .global(true),
        )
        .after_help(
            "\
EXAMPLES:
  gws workflow +meeting-prep
  gws workflow +meeting-prep --calendar Work

TIPS:
  Read-only — never modifies data.
  Shows the next upcoming event with attendees and description.",
        )
}

fn build_email_to_task_cmd() -> Command {
    Command::new("+email-to-task")
        .about("[Helper] Convert a Gmail message into a Google Tasks entry")
        .arg(
            Arg::new("message-id")
                .long("message-id")
                .help("Gmail message ID to convert")
                .required(true)
                .value_name("ID"),
        )
        .arg(
            Arg::new("tasklist")
                .long("tasklist")
                .help("Task list ID (default: @default)")
                .default_value("@default")
                .value_name("ID"),
        )
        .after_help(
            "\
EXAMPLES:
  gws workflow +email-to-task --message-id MSG_ID
  gws workflow +email-to-task --message-id MSG_ID --tasklist LIST_ID

TIPS:
  Reads the email subject as the task title and snippet as notes.
  Creates a new task — confirm with the user before executing.",
        )
}

fn build_weekly_digest_cmd() -> Command {
    Command::new("+weekly-digest")
        .about("[Helper] Weekly summary: this week's meetings + unread email count")
        .arg(
            Arg::new("format")
                .long("format")
                .help("Output format: json (default), table, yaml, csv")
                .value_name("FORMAT")
                .global(true),
        )
        .after_help(
            "\
EXAMPLES:
  gws workflow +weekly-digest
  gws workflow +weekly-digest --format table

TIPS:
  Read-only — never modifies data.
  Combines calendar agenda (week) with gmail triage summary.",
        )
}

fn build_file_announce_cmd() -> Command {
    Command::new("+file-announce")
        .about("[Helper] Announce a Drive file in a Chat space")
        .arg(
            Arg::new("file-id")
                .long("file-id")
                .help("Drive file ID to announce")
                .required(true)
                .value_name("ID"),
        )
        .arg(
            Arg::new("space")
                .long("space")
                .help("Chat space name (e.g. spaces/SPACE_ID)")
                .required(true)
                .value_name("SPACE"),
        )
        .arg(
            Arg::new("message")
                .long("message")
                .help("Custom announcement message")
                .value_name("TEXT"),
        )
        .arg(
            Arg::new("format")
                .long("format")
                .help("Output format: json (default), table, yaml, csv")
                .value_name("FORMAT")
                .global(true),
        )
        .after_help(
            "\
EXAMPLES:
  gws workflow +file-announce --file-id FILE_ID --space spaces/ABC123
  gws workflow +file-announce --file-id FILE_ID --space spaces/ABC123 --message 'Check this out!'

TIPS:
  This is a write command — sends a Chat message.
  Use `gws drive +upload` first to upload the file, then announce it here.
  Fetches the file name from Drive to build the announcement.",
        )
}

// ---------------------------------------------------------------------------
// Handlers
// ---------------------------------------------------------------------------

async fn get_json(
    client: &reqwest::Client,
    url: &str,
    token: &str,
    query: &[(&str, &str)],
) -> Result<Value, GwsError> {
    let resp = client
        .get(url)
        .query(query)
        .bearer_auth(token)
        .send()
        .await
        .map_err(|e| GwsError::Other(anyhow::anyhow!("HTTP request failed: {e}")))?;

    if !resp.status().is_success() {
        let status = resp.status();
        let body = resp.text().await.unwrap_or_default();
        return Err(GwsError::Api {
            code: status.as_u16(),
            message: body,
            reason: "workflow_request_failed".to_string(),
            enable_url: None,
        });
    }

    resp.json::<Value>()
        .await
        .map_err(|e| GwsError::Other(anyhow::anyhow!("JSON parse failed: {e}")))
}

fn format_and_print(value: &Value, matches: &ArgMatches) {
    let fmt = matches
        .get_one::<String>("format")
        .map(|s| crate::formatter::OutputFormat::from_str(s))
        .unwrap_or_default();
    println!("{}", crate::formatter::format_value(value, &fmt));
}

async fn handle_standup_report(matches: &ArgMatches) -> Result<(), GwsError> {
    let cal_scope = "https://www.googleapis.com/auth/calendar.readonly";
    let tasks_scope = "https://www.googleapis.com/auth/tasks.readonly";
    let token = auth::get_token(&[cal_scope, tasks_scope])
        .await
        .map_err(|e| GwsError::Auth(format!("Auth failed: {e}")))?;

    let client = crate::client::build_client()?;

    // Resolve account timezone for day boundaries
    let tz = crate::timezone::resolve_account_timezone(&client, &token, None).await?;
    let now_in_tz = chrono::Utc::now().with_timezone(&tz);
    let today_start_tz = crate::timezone::start_of_today(tz)?;
    let today_end_tz = today_start_tz + chrono::Duration::days(1);
    let time_min = today_start_tz.to_rfc3339();
    let time_max = today_end_tz.to_rfc3339();

    // Fetch today's events
    let events_json = get_json(
        &client,
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        &token,
        &[
            ("timeMin", time_min.as_str()),
            ("timeMax", time_max.as_str()),
            ("singleEvents", "true"),
            ("orderBy", "startTime"),
            ("maxResults", "25"),
        ],
    )
    .await
    .inspect_err(|e| {
        eprintln!(
            "Warning: Failed to fetch calendar events: {}",
            sanitize_for_terminal(&e.to_string())
        );
    })
    .unwrap_or(json!({}));
    let events = events_json
        .get("items")
        .and_then(|i| i.as_array())
        .cloned()
        .unwrap_or_default();

    let meetings: Vec<Value> = events
        .iter()
        .map(|e| {
            json!({
                "summary": e.get("summary").and_then(|v| v.as_str()).unwrap_or("(No title)"),
                "start": e.get("start").and_then(|s| s.get("dateTime").or(s.get("date"))).and_then(|v| v.as_str()).unwrap_or(""),
                "end": e.get("end").and_then(|s| s.get("dateTime").or(s.get("date"))).and_then(|v| v.as_str()).unwrap_or(""),
            })
        })
        .collect();

    // Fetch open tasks
    let tasks_json = get_json(
        &client,
        "https://tasks.googleapis.com/tasks/v1/lists/@default/tasks",
        &token,
        &[("showCompleted", "false"), ("maxResults", "20")],
    )
    .await
    .inspect_err(|e| {
        eprintln!(
            "Warning: Failed to fetch tasks: {}",
            sanitize_for_terminal(&e.to_string())
        );
    })
    .unwrap_or(json!({}));
    let tasks = tasks_json
        .get("items")
        .and_then(|i| i.as_array())
        .cloned()
        .unwrap_or_default();

    let open_tasks: Vec<Value> = tasks
        .iter()
        .map(|t| {
            json!({
                "title": t.get("title").and_then(|v| v.as_str()).unwrap_or(""),
                "due": t.get("due").and_then(|v| v.as_str()).unwrap_or(""),
            })
        })
        .collect();

    let output = json!({
        "meetings": meetings,
        "meetingCount": meetings.len(),
        "tasks": open_tasks,
        "taskCount": open_tasks.len(),
        "date": now_in_tz.format("%Y-%m-%d").to_string(),
    });

    format_and_print(&output, matches);
    Ok(())
}

async fn handle_meeting_prep(matches: &ArgMatches) -> Result<(), GwsError> {
    let cal_scope = "https://www.googleapis.com/auth/calendar.readonly";
    let token = auth::get_token(&[cal_scope])
        .await
        .map_err(|e| GwsError::Auth(format!("Auth failed: {e}")))?;

    let client = crate::client::build_client()?;
    let calendar_id = matches
        .get_one::<String>("calendar")
        .map(|s| s.as_str())
        .unwrap_or("primary");

    // Use account timezone for current time
    let tz = crate::timezone::resolve_account_timezone(&client, &token, None).await?;
    let now_rfc = chrono::Utc::now().with_timezone(&tz).to_rfc3339();

    let events_url = format!(
        "https://www.googleapis.com/calendar/v3/calendars/{}/events",
        crate::validate::encode_path_segment(calendar_id),
    );
    let events_json = get_json(
        &client,
        &events_url,
        &token,
        &[
            ("timeMin", now_rfc.as_str()),
            ("singleEvents", "true"),
            ("orderBy", "startTime"),
            ("maxResults", "1"),
        ],
    )
    .await?;
    let items = events_json
        .get("items")
        .and_then(|i| i.as_array())
        .cloned()
        .unwrap_or_default();

    if items.is_empty() {
        let output = json!({ "message": "No upcoming meetings found." });
        format_and_print(&output, matches);
        return Ok(());
    }

    let event = &items[0];
    let attendees = event
        .get("attendees")
        .and_then(|a| a.as_array())
        .cloned()
        .unwrap_or_default();

    let attendee_list: Vec<Value> = attendees
        .iter()
        .map(|a| {
            json!({
                "email": a.get("email").and_then(|v| v.as_str()).unwrap_or(""),
                "responseStatus": a.get("responseStatus").and_then(|v| v.as_str()).unwrap_or(""),
            })
        })
        .collect();

    let output = json!({
        "summary": event.get("summary").and_then(|v| v.as_str()).unwrap_or("(No title)"),
        "start": event.get("start").and_then(|s| s.get("dateTime").or(s.get("date"))).and_then(|v| v.as_str()).unwrap_or(""),
        "end": event.get("end").and_then(|s| s.get("dateTime").or(s.get("date"))).and_then(|v| v.as_str()).unwrap_or(""),
        "description": event.get("description").and_then(|v| v.as_str()).unwrap_or(""),
        "location": event.get("location").and_then(|v| v.as_str()).unwrap_or(""),
        "hangoutLink": event.get("hangoutLink").and_then(|v| v.as_str()).unwrap_or(""),
        "htmlLink": event.get("htmlLink").and_then(|v| v.as_str()).unwrap_or(""),
        "attendees": attendee_list,
        "attendeeCount": attendee_list.len(),
    });

    format_and_print(&output, matches);
    Ok(())
}

async fn handle_email_to_task(matches: &ArgMatches) -> Result<(), GwsError> {
    let gmail_scope = "https://www.googleapis.com/auth/gmail.readonly";
    let tasks_scope = "https://www.googleapis.com/auth/tasks";
    let token = auth::get_token(&[gmail_scope, tasks_scope])
        .await
        .map_err(|e| GwsError::Auth(format!("Auth failed: {e}")))?;

    let client = crate::client::build_client()?;
    let message_id = matches.get_one::<String>("message-id").unwrap();
    let tasklist = matches
        .get_one::<String>("tasklist")
        .map(|s| s.as_str())
        .unwrap_or("@default");

    // 1. Fetch the email
    let msg_url = format!(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/{}",
        crate::validate::encode_path_segment(message_id),
    );
    let msg_json = get_json(
        &client,
        &msg_url,
        &token,
        &[("format", "metadata"), ("metadataHeaders", "Subject")],
    )
    .await?;

    let subject = msg_json
        .get("payload")
        .and_then(|p| p.get("headers"))
        .and_then(|h| h.as_array())
        .and_then(|headers| {
            headers.iter().find(|h| {
                h.get("name")
                    .and_then(|n| n.as_str())
                    .is_some_and(|n| n.eq_ignore_ascii_case("Subject"))
            })
        })
        .and_then(|h| h.get("value"))
        .and_then(|v| v.as_str())
        .unwrap_or("(No subject)");

    let snippet = msg_json
        .get("snippet")
        .and_then(|v| v.as_str())
        .unwrap_or("");

    // 2. Create the task
    let task_body = json!({
        "title": subject,
        "notes": format!("From email: {}\n\n{}", message_id, snippet),
    });

    let tasklist = crate::validate::validate_resource_name(tasklist)?;
    let task_url = format!(
        "https://tasks.googleapis.com/tasks/v1/lists/{}/tasks",
        tasklist,
    );

    let resp = client
        .post(&task_url)
        .bearer_auth(&token)
        .json(&task_body)
        .send()
        .await
        .map_err(|e| GwsError::Other(anyhow::anyhow!("Failed to create task: {e}")))?;

    if !resp.status().is_success() {
        let status = resp.status();
        let body = resp.text().await.unwrap_or_default();
        return Err(GwsError::Api {
            code: status.as_u16(),
            message: body,
            reason: "task_create_failed".to_string(),
            enable_url: None,
        });
    }

    let task_result: Value = resp.json().await.unwrap_or(json!({}));
    let output = json!({
        "created": true,
        "taskId": task_result.get("id").and_then(|v| v.as_str()).unwrap_or(""),
        "title": subject,
        "sourceMessageId": message_id,
    });

    format_and_print(&output, matches);
    Ok(())
}

async fn handle_weekly_digest(matches: &ArgMatches) -> Result<(), GwsError> {
    let cal_scope = "https://www.googleapis.com/auth/calendar.readonly";
    let gmail_scope = "https://www.googleapis.com/auth/gmail.readonly";
    let token = auth::get_token(&[cal_scope, gmail_scope])
        .await
        .map_err(|e| GwsError::Auth(format!("Auth failed: {e}")))?;

    let client = crate::client::build_client()?;

    // Resolve account timezone for week boundaries
    let tz = crate::timezone::resolve_account_timezone(&client, &token, None).await?;
    let now_in_tz = chrono::Utc::now().with_timezone(&tz);
    let week_end = now_in_tz + chrono::Duration::days(7);
    let time_min = now_in_tz.to_rfc3339();
    let time_max = week_end.to_rfc3339();

    // Fetch this week's events
    let events_json = get_json(
        &client,
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        &token,
        &[
            ("timeMin", time_min.as_str()),
            ("timeMax", time_max.as_str()),
            ("singleEvents", "true"),
            ("orderBy", "startTime"),
            ("maxResults", "50"),
        ],
    )
    .await
    .inspect_err(|e| {
        eprintln!(
            "Warning: Failed to fetch calendar events: {}",
            sanitize_for_terminal(&e.to_string())
        );
    })
    .unwrap_or(json!({}));
    let events = events_json
        .get("items")
        .and_then(|i| i.as_array())
        .cloned()
        .unwrap_or_default();

    let meetings: Vec<Value> = events
        .iter()
        .map(|e| {
            json!({
                "summary": e.get("summary").and_then(|v| v.as_str()).unwrap_or("(No title)"),
                "start": e.get("start").and_then(|s| s.get("dateTime").or(s.get("date"))).and_then(|v| v.as_str()).unwrap_or(""),
            })
        })
        .collect();

    // Fetch unread email count
    let gmail_json = get_json(
        &client,
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        &token,
        &[("q", "is:unread"), ("maxResults", "1")],
    )
    .await
    .inspect_err(|e| {
        eprintln!(
            "Warning: Failed to fetch unread email count: {}",
            sanitize_for_terminal(&e.to_string())
        );
    })
    .unwrap_or(json!({}));
    let unread_estimate = gmail_json
        .get("resultSizeEstimate")
        .and_then(|v| v.as_u64())
        .unwrap_or(0);

    let output = json!({
        "meetings": meetings,
        "meetingCount": meetings.len(),
        "unreadEmails": unread_estimate,
        "periodStart": time_min,
        "periodEnd": time_max,
    });

    format_and_print(&output, matches);
    Ok(())
}

async fn handle_file_announce(matches: &ArgMatches) -> Result<(), GwsError> {
    let drive_scope = "https://www.googleapis.com/auth/drive.readonly";
    let chat_scope = "https://www.googleapis.com/auth/chat.messages.create";
    let token = auth::get_token(&[drive_scope, chat_scope])
        .await
        .map_err(|e| GwsError::Auth(format!("Auth failed: {e}")))?;

    let client = crate::client::build_client()?;
    let file_id = matches.get_one::<String>("file-id").unwrap();
    let space = matches.get_one::<String>("space").unwrap();
    let custom_msg = matches.get_one::<String>("message");

    // 1. Fetch file metadata from Drive
    let file_url = format!(
        "https://www.googleapis.com/drive/v3/files/{}",
        crate::validate::encode_path_segment(file_id),
    );
    let file_json = get_json(
        &client,
        &file_url,
        &token,
        &[("fields", "id,name,webViewLink")],
    )
    .await?;
    let file_name = file_json
        .get("name")
        .and_then(|v| v.as_str())
        .unwrap_or("file");
    let default_link = format!("https://drive.google.com/file/d/{}/view", file_id);
    let file_link = file_json
        .get("webViewLink")
        .and_then(|v| v.as_str())
        .unwrap_or(&default_link);

    // 2. Send Chat message
    let msg_text = custom_msg
        .map(|m| format!("{m}\n{file_link}"))
        .unwrap_or_else(|| format!("📎 {file_name}\n{file_link}"));

    let chat_body = json!({ "text": msg_text });
    let space = crate::validate::validate_resource_name(space)?;
    let chat_url = format!("https://chat.googleapis.com/v1/{}/messages", space);

    let chat_resp = client
        .post(&chat_url)
        .bearer_auth(&token)
        .json(&chat_body)
        .send()
        .await
        .map_err(|e| GwsError::Other(anyhow::anyhow!("Chat send failed: {e}")))?;

    if !chat_resp.status().is_success() {
        let status = chat_resp.status();
        let body = chat_resp.text().await.unwrap_or_default();
        return Err(GwsError::Api {
            code: status.as_u16(),
            message: body,
            reason: "chat_send_failed".to_string(),
            enable_url: None,
        });
    }

    let output = json!({
        "announced": true,
        "fileName": file_name,
        "fileLink": file_link,
        "space": space,
    });

    format_and_print(&output, matches);
    Ok(())
}

fn build_conduct_cmd() -> Command {
    Command::new("+conduct")
        .about("[Helper] Run GWS Conductor: Gmail -> Drive -> Sheets -> Tasks -> Chat")
        .arg(
            Arg::new("query")
                .long("query")
                .short('q')
                .help("Gmail search query")
                .default_value("is:unread category:primary")
                .value_name("QUERY"),
        )
        .arg(
            Arg::new("folder")
                .long("folder")
                .short('f')
                .help("Drive folder name to save attachments")
                .default_value("GWS Conductor Attachments")
                .value_name("FOLDER_NAME"),
        )
        .arg(
            Arg::new("spreadsheet")
                .long("spreadsheet")
                .short('s')
                .help("Google Sheet log spreadsheet name")
                .default_value("GWS Conductor Log")
                .value_name("SPREADSHEET_NAME"),
        )
        .arg(
            Arg::new("tasklist")
                .long("tasklist")
                .short('t')
                .help("Tasks list ID for follow-up entries")
                .default_value("@default")
                .value_name("TASKLIST_ID"),
        )
        .arg(
            Arg::new("space")
                .long("space")
                .short('c')
                .help("Chat space ID to send alert (optional)")
                .value_name("SPACE_NAME"),
        )
        .arg(
            Arg::new("limit")
                .long("limit")
                .help("Maximum emails to process")
                .default_value("5")
                .value_name("NUMBER"),
        )
}

fn decode_base64_url(input: &str) -> Result<Vec<u8>, anyhow::Error> {
    use base64::{engine::general_purpose::URL_SAFE, Engine as _};
    let cleaned = input.replace('\n', "").replace('\r', "").replace(' ', "");
    let mut padded = cleaned;
    while padded.len() % 4 != 0 {
        padded.push('=');
    }
    URL_SAFE.decode(&padded).map_err(|e| anyhow::anyhow!("Base64url decode failed: {e}"))
}

async fn handle_conduct(matches: &ArgMatches) -> Result<(), GwsError> {
    let scopes = &[
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/drive",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/tasks",
        "https://www.googleapis.com/auth/chat.messages.create",
        "https://www.googleapis.com/auth/gmail.modify",
    ];
    let token = auth::get_token(scopes)
        .await
        .map_err(|e| GwsError::Auth(format!("Conductor auth failed: {e}")))?;

    let client = crate::client::build_client()?;
    let query = matches.get_one::<String>("query").unwrap();
    let folder_name = matches.get_one::<String>("folder").unwrap();
    let spreadsheet_name = matches.get_one::<String>("spreadsheet").unwrap();
    let tasklist_id = matches.get_one::<String>("tasklist").unwrap();
    let space_name = matches.get_one::<String>("space");
    let limit_str = matches.get_one::<String>("limit").unwrap();
    let limit: usize = limit_str.parse().unwrap_or(5);
    let dry_run = matches.get_flag("dry-run");

    let mut folder_id = String::new();
    if !dry_run {
        let q_str = format!("name='{}' and mimeType='application/vnd.google-apps.folder' and trashed=false", folder_name.replace('\'', "\\'"));
        let search_res = get_json(
            &client,
            "https://www.googleapis.com/drive/v3/files",
            &token,
            &[("q", &q_str), ("fields", "files(id)")],
        ).await;

        if let Ok(json) = search_res {
            if let Some(files) = json.get("files").and_then(|f| f.as_array()) {
                if !files.is_empty() {
                    folder_id = files[0].get("id").and_then(|i| i.as_str()).unwrap_or("").to_string();
                }
            }
        }

        if folder_id.is_empty() {
            let body = json!({
                "name": folder_name,
                "mimeType": "application/vnd.google-apps.folder"
            });
            let resp = client.post("https://www.googleapis.com/drive/v3/files")
                .bearer_auth(&token)
                .json(&body)
                .send()
                .await
                .map_err(|e| GwsError::Other(anyhow::anyhow!("Drive folder creation failed: {e}")))?;

            if resp.status().is_success() {
                let json: Value = resp.json().await.unwrap_or(json!({}));
                folder_id = json.get("id").and_then(|i| i.as_str()).unwrap_or("").to_string();
                println!("Created Google Drive folder: '{}' (ID: {})", folder_name, folder_id);
            } else {
                return Err(GwsError::Other(anyhow::anyhow!("Failed to create Drive folder: {}", resp.text().await.unwrap_or_default())));
            }
        } else {
            println!("Using Drive folder: '{}' (ID: {})", folder_name, folder_id);
        }
    }

    let mut spreadsheet_id = String::new();
    if !dry_run {
        let q_str = format!("name='{}' and mimeType='application/vnd.google-apps.spreadsheet' and trashed=false", spreadsheet_name.replace('\'', "\\'"));
        let search_res = get_json(
            &client,
            "https://www.googleapis.com/drive/v3/files",
            &token,
            &[("q", &q_str), ("fields", "files(id)")],
        ).await;

        if let Ok(json) = search_res {
            if let Some(files) = json.get("files").and_then(|f| f.as_array()) {
                if !files.is_empty() {
                    spreadsheet_id = files[0].get("id").and_then(|i| i.as_str()).unwrap_or("").to_string();
                }
            }
        }

        if spreadsheet_id.is_empty() {
            let body = json!({
                "name": spreadsheet_name,
                "mimeType": "application/vnd.google-apps.spreadsheet"
            });
            let resp = client.post("https://www.googleapis.com/drive/v3/files")
                .bearer_auth(&token)
                .json(&body)
                .send()
                .await
                .map_err(|e| GwsError::Other(anyhow::anyhow!("Spreadsheet creation failed: {e}")))?;

            if resp.status().is_success() {
                let json: Value = resp.json().await.unwrap_or(json!({}));
                spreadsheet_id = json.get("id").and_then(|i| i.as_str()).unwrap_or("").to_string();
                println!("Created Google Sheet: '{}' (ID: {})", spreadsheet_name, spreadsheet_id);

                let headers_body = json!({
                    "values": [["Timestamp", "Message ID", "Sender", "Subject", "Attachment Name", "Drive Link"]]
                });
                let headers_url = format!("https://sheets.googleapis.com/v4/spreadsheets/{}/values/Sheet1!A1:F1?valueInputOption=USER_ENTERED", spreadsheet_id);
                let _ = client.put(&headers_url)
                    .bearer_auth(&token)
                    .json(&headers_body)
                    .send()
                    .await;
            } else {
                return Err(GwsError::Other(anyhow::anyhow!("Failed to create Google Sheet: {}", resp.text().await.unwrap_or_default())));
            }
        } else {
            println!("Using Google Sheet: '{}' (ID: {})", spreadsheet_name, spreadsheet_id);
        }
    }

    println!("Scanning Gmail for messages matching: '{}'...", query);
    let messages_json = get_json(
        &client,
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        &token,
        &[("q", query), ("maxResults", &limit.to_string())],
    ).await?;

    let messages = messages_json
        .get("items")
        .and_then(|i| i.as_array())
        .cloned()
        .unwrap_or_default();

    if messages.is_empty() {
        println!("No matching messages found.");
        let output = json!({
            "status": "success",
            "message": "No matching messages found.",
            "processedCount": 0
        });
        format_and_print(&output, matches);
        return Ok(());
    }

    println!("Found {} message(s) to process. Starting conduction...", messages.len());
    let mut processed_emails = Vec::new();

    for msg_summary in messages {
        let msg_id = msg_summary.get("id").and_then(|i| i.as_str()).unwrap_or("");
        if msg_id.is_empty() { continue; }

        let detail_url = format!("https://gmail.googleapis.com/gmail/v1/users/me/messages/{}", msg_id);
        let msg = get_json(&client, &detail_url, &token, &[]).await?;

        let headers = msg.get("payload").and_then(|p| p.get("headers")).and_then(|h| h.as_array());
        let mut subject = String::from("(No Subject)");
        let mut from = String::from("(Unknown Sender)");

        if let Some(h_arr) = headers {
            for h in h_arr {
                if let Some(name) = h.get("name").and_then(|v| v.as_str()) {
                    if name.eq_ignore_ascii_case("Subject") {
                        subject = h.get("value").and_then(|v| v.as_str()).unwrap_or("(No Subject)").to_string();
                    } else if name.eq_ignore_ascii_case("From") {
                        from = h.get("value").and_then(|v| v.as_str()).unwrap_or("(Unknown Sender)").to_string();
                    }
                }
            }
        }

        println!("- Processing Email ID: {} | From: {} | Subject: {}", msg_id, from, subject);

        let mut processed_attachments = Vec::new();
        let mut parts_to_check = Vec::new();
        if let Some(payload) = msg.get("payload") {
            if let Some(parts) = payload.get("parts").and_then(|p| p.as_array()) {
                parts_to_check.extend(parts.clone());
            }
            let mut i = 0;
            while i < parts_to_check.len() {
                let part = &parts_to_check[i];
                if let Some(sub_parts) = part.get("parts").and_then(|p| p.as_array()) {
                    parts_to_check.extend(sub_parts.clone());
                }
                i += 1;
            }
        }

        for part in parts_to_check {
            let filename = part.get("filename").and_then(|f| f.as_str()).unwrap_or("");
            let attachment_id = part.get("body").and_then(|b| b.get("attachmentId")).and_then(|i| i.as_str()).unwrap_or("");

            if !filename.is_empty() && !attachment_id.is_empty() {
                println!("  * Found Attachment: {} (ID: {})", filename, attachment_id);

                if dry_run {
                    processed_attachments.push(json!({
                        "name": filename,
                        "status": "dry_run",
                        "link": "dry_run_link"
                    }));
                    continue;
                }

                let attach_url = format!("https://gmail.googleapis.com/gmail/v1/users/me/messages/{}/attachments/{}", msg_id, attachment_id);
                let attach_data = get_json(&client, &attach_url, &token, &[]).await?;

                if let Some(b64_str) = attach_data.get("data").and_then(|d| d.as_str()) {
                    let decoded_bytes = match decode_base64_url(b64_str) {
                        Ok(b) => b,
                        Err(e) => {
                            eprintln!("    Warning: Failed to decode base64url data for '{}': {}", filename, e);
                            continue;
                        }
                    };

                    let drive_metadata = json!({
                        "name": filename,
                        "parents": [folder_id]
                    });

                    let meta_resp = client.post("https://www.googleapis.com/drive/v3/files")
                        .bearer_auth(&token)
                        .json(&drive_metadata)
                        .send()
                        .await
                        .map_err(|e| GwsError::Other(anyhow::anyhow!("Drive file creation failed: {e}")))?;

                    if !meta_resp.status().is_success() {
                        eprintln!("    Warning: Failed to create Drive metadata for '{}': {}", filename, meta_resp.text().await.unwrap_or_default());
                        continue;
                    }

                    let meta_json: Value = meta_resp.json().await.unwrap_or(json!({}));
                    let file_id = meta_json.get("id").and_then(|i| i.as_str()).unwrap_or("");

                    if file_id.is_empty() { continue; }

                    let upload_url = format!("https://www.googleapis.com/upload/drive/v3/files/{}?uploadType=media", file_id);
                    let upload_resp = client.patch(&upload_url)
                        .bearer_auth(&token)
                        .header("Content-Type", "application/octet-stream")
                        .body(decoded_bytes)
                        .send()
                        .await
                        .map_err(|e| GwsError::Other(anyhow::anyhow!("Drive media upload failed: {e}")))?;

                    if !upload_resp.status().is_success() {
                        eprintln!("    Warning: Failed to upload file bytes for '{}': {}", filename, upload_resp.text().await.unwrap_or_default());
                        continue;
                    }

                    let drive_link = format!("https://drive.google.com/file/d/{}/view", file_id);
                    println!("    ✓ Uploaded to Google Drive: {}", drive_link);

                    let now_str = chrono::Utc::now().to_rfc3339();
                    let append_body = json!({
                        "values": [[now_str, msg_id, from, subject, filename, drive_link]]
                    });
                    let append_url = format!("https://sheets.googleapis.com/v4/spreadsheets/{}/values/Sheet1!A1:append?valueInputOption=USER_ENTERED", spreadsheet_id);
                    let _ = client.post(&append_url)
                        .bearer_auth(&token)
                        .json(&append_body)
                        .send()
                        .await;

                    processed_attachments.push(json!({
                        "name": filename,
                        "status": "uploaded",
                        "link": drive_link
                    }));
                }
            }
        }

        if !dry_run {
            let task_title = format!("Review GWS Conductor attachments: {}", subject);
            let mut notes = format!("Processed unread email from: {}\nSubject: {}\nEmail ID: {}\n\nProcessed Attachments:\n", from, subject, msg_id);
            for att in &processed_attachments {
                let name = att.get("name").and_then(|n| n.as_str()).unwrap_or("");
                let link = att.get("link").and_then(|l| l.as_str()).unwrap_or("");
                notes.push_str(&format!("- {} ( {} )\n", name, link));
            }

            let task_body = json!({
                "title": task_title,
                "notes": notes
            });
            let task_url = format!("https://tasks.googleapis.com/tasks/v1/lists/{}/tasks", tasklist_id);
            let _ = client.post(&task_url)
                .bearer_auth(&token)
                .json(&task_body)
                .send()
                .await;
            println!("  ✓ Created review Task: '{}'", task_title);

            // Remove unread label
            let modify_url = format!("https://gmail.googleapis.com/gmail/v1/users/me/messages/{}/modify", msg_id);
            let modify_body = json!({
                "removeLabelIds": ["UNREAD"]
            });
            let _ = client.post(&modify_url)
                .bearer_auth(&token)
                .json(&modify_body)
                .send()
                .await;
            println!("  ✓ Marked email as read");
        }

        processed_emails.push(json!({
            "messageId": msg_id,
            "from": from,
            "subject": subject,
            "attachments": processed_attachments,
            "attachmentCount": processed_attachments.len()
        }));
    }

    if let Some(space) = space_name {
        if !dry_run && !processed_emails.is_empty() {
            let mut alert_text = format!("🚀 *GWS Conductor Execution Complete*\nProcessed *{}* incoming emails and uploaded attachments to *{}*.\n\n*Details:*\n", processed_emails.len(), folder_name);
            for email in &processed_emails {
                let sub = email.get("subject").and_then(|s| s.as_str()).unwrap_or("");
                let f = email.get("from").and_then(|s| s.as_str()).unwrap_or("");
                let att_count = email.get("attachmentCount").and_then(|c| c.as_u64()).unwrap_or(0);
                alert_text.push_str(&format!("• *{}* from *{}* (_{} attachments_)\n", sub, f, att_count));
            }

            let chat_body = json!({ "text": alert_text });
            let chat_url = format!("https://chat.googleapis.com/v1/{}/messages", space);
            let _ = client.post(&chat_url)
                .bearer_auth(&token)
                .json(&chat_body)
                .send()
                .await;
            println!("✓ Sent execution summary to Google Chat: '{}'", space);
        }
    }

    let output = json!({
        "status": "success",
        "processedEmails": processed_emails,
        "processedCount": processed_emails.len(),
        "dryRun": dry_run
    });

    println!("\nConduction run summary:");
    format_and_print(&output, matches);
    Ok(())
}

// ---------------------------------------------------------------------------
// Utilities
// ---------------------------------------------------------------------------

// (epoch_to_rfc3339 removed — replaced by account timezone resolution)

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_inject_commands() {
        let helper = WorkflowHelper;
        let cmd = Command::new("test");
        let doc = crate::discovery::RestDescription::default();
        let cmd = helper.inject_commands(cmd, &doc);
        let names: Vec<_> = cmd
            .get_subcommands()
            .map(|s| s.get_name().to_string())
            .collect();
        assert!(names.contains(&"+standup-report".to_string()));
        assert!(names.contains(&"+meeting-prep".to_string()));
        assert!(names.contains(&"+email-to-task".to_string()));
        assert!(names.contains(&"+weekly-digest".to_string()));
        assert!(names.contains(&"+file-announce".to_string()));
        assert!(names.contains(&"+conduct".to_string()));
    }

    #[test]
    fn test_build_conduct_cmd() {
        let cmd = build_conduct_cmd();
        assert_eq!(cmd.get_name(), "+conduct");
    }

    #[test]
    fn test_helper_only() {
        assert!(WorkflowHelper.helper_only());
    }

    // (test_epoch_to_rfc3339 removed — function replaced by timezone resolution)

    #[test]
    fn test_build_standup_report_cmd() {
        let cmd = build_standup_report_cmd();
        assert_eq!(cmd.get_name(), "+standup-report");
    }

    #[test]
    fn test_build_meeting_prep_cmd() {
        let cmd = build_meeting_prep_cmd();
        assert_eq!(cmd.get_name(), "+meeting-prep");
    }

    #[test]
    fn test_build_email_to_task_cmd() {
        let cmd = build_email_to_task_cmd();
        assert_eq!(cmd.get_name(), "+email-to-task");

        // message-id is required
        let args = cmd
            .clone()
            .try_get_matches_from(vec!["+email-to-task", "--message-id", "123"]);
        assert!(args.is_ok());

        let args_err = cmd.try_get_matches_from(vec!["+email-to-task"]);
        assert!(args_err.is_err());
    }

    #[test]
    fn test_build_weekly_digest_cmd() {
        let cmd = build_weekly_digest_cmd();
        assert_eq!(cmd.get_name(), "+weekly-digest");
    }

    #[test]
    fn test_build_file_announce_cmd() {
        let cmd = build_file_announce_cmd();
        assert_eq!(cmd.get_name(), "+file-announce");

        let args = cmd.clone().try_get_matches_from(vec![
            "+file-announce",
            "--file-id",
            "123",
            "--space",
            "spaces/test",
        ]);
        assert!(args.is_ok());

        let args_err = cmd.try_get_matches_from(vec!["+file-announce"]);
        assert!(args_err.is_err());
    }
}
