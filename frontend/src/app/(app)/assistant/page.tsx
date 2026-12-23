"use client";

import * as React from "react";
import {
  Bot,
  Link2,
  Loader2,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/misc";
import { DisclaimerBanner, RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { LANGUAGE_OPTIONS, SUGGESTED_CHAT_QUESTIONS } from "@/lib/constants";
import { toast } from "@/hooks/use-toast";
import type { LanguageOption, URLAnalyzeResponse } from "@/types";

interface ChatMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
  responseType?: string;
  linkReport?: URLAnalyzeResponse | null;
}

export default function AssistantPage() {
  const { user, accessToken, authMode, latestScanContext } = useAuth();
  const [mode, setMode] = React.useState<"safety" | "link">("safety");
  const [language, setLanguage] = React.useState<LanguageOption>("auto");
  const [sessionId, setSessionId] = React.useState<string | null>(null);
  const [input, setInput] = React.useState("");
  const [sending, setSending] = React.useState(false);
  const [messages, setMessages] = React.useState<ChatMsg[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I'm the ScamShield Cyber Safety Assistant. Ask me about suspicious SMS/WhatsApp messages, OTP/UPI safety, or paste a URL to verify in English, Telugu, or Roman Telugu.",
      responseType: "system-intro",
    },
  ]);

  const bottomRef = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  // Load most recent chat session from Local SQLite or Supabase when signed in
  React.useEffect(() => {
    if (!user?.id) return;
    if (authMode === "local") {
      if (!accessToken) return;
      api
        .getChatHistory(accessToken)
        .then((res) => {
          if (res.session_id) setSessionId(res.session_id);
          if (res.messages?.length) {
            setMessages(
              res.messages.map((r) => ({
                id: r.id,
                role: r.role,
                content: r.content,
                responseType: r.response_type ?? undefined,
              }))
            );
          }
        })
        .catch(() => {});
      return;
    }
    const supabase = createClient();
    supabase
      .from("chat_sessions")
      .select("id")
      .eq("user_id", user.id)
      .order("updated_at", { ascending: false })
      .limit(1)
      .then(async ({ data }) => {
        if (!data?.length) return;
        const sid = data[0].id;
        setSessionId(sid);
        const { data: rows } = await supabase
          .from("chat_messages")
          .select("id, role, content, response_type")
          .eq("session_id", sid)
          .order("created_at", { ascending: true });
        if (rows?.length) {
          setMessages(
            rows.map((r) => ({
              id: r.id,
              role: r.role as "user" | "assistant",
              content: r.content,
              responseType: r.response_type ?? undefined,
            }))
          );
        }
      });
  }, [authMode, accessToken, user?.id]);

  const persistMessage = async (
    sid: string,
    role: "user" | "assistant",
    content: string,
    responseType?: string
  ) => {
    if (authMode !== "supabase" || !user?.id) return;
    const supabase = createClient();
    const { error } = await supabase.from("chat_messages").insert({
      session_id: sid,
      user_id: user.id,
      role,
      content,
      response_type: responseType ?? null,
    });
    if (error) {
      toast({
        title: "Chat message not saved",
        description: error.message,
        variant: "destructive",
      });
      return;
    }
    await supabase
      .from("chat_sessions")
      .update({ updated_at: new Date().toISOString() })
      .eq("id", sid)
      .eq("user_id", user.id);
  };

  const ensureSession = async (firstTitle: string): Promise<string | null> => {
    if (authMode !== "supabase" || !user?.id) return sessionId;
    if (sessionId) return sessionId;
    const supabase = createClient();
    const { data } = await supabase
      .from("chat_sessions")
      .insert({
        user_id: user.id,
        title: firstTitle.slice(0, 60) || "Cyber Safety Chat",
        mode,
      })
      .select("id")
      .single();
    if (data?.id) {
      setSessionId(data.id);
      return data.id;
    }
    return null;
  };

  const sendMessage = async (textToSend?: string) => {
    const content = (textToSend ?? input).trim();
    if (!content || sending) return;
    setInput("");

    const userMsg: ChatMsg = {
      id: `u-${Date.now()}`,
      role: "user",
      content,
    };
    setMessages((prev) => [...prev, userMsg]);
    setSending(true);

    try {
      const sid = await ensureSession(content);
      if (sid && authMode === "supabase") await persistMessage(sid, "user", content);

      const res = await api.chat(
        {
          message: content,
          language,
          mode,
          scan_context: latestScanContext,
          session_id: sid,
        },
        accessToken
      );

      if (res.session_id) setSessionId(res.session_id);
      const botMsg: ChatMsg = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: res.assistant_response,
        responseType: res.response_type,
        linkReport: res.structured_link_report ?? null,
      };
      setMessages((prev) => [...prev, botMsg]);
      if (sid && authMode === "supabase") await persistMessage(sid, "assistant", res.assistant_response, res.response_type);
    } catch (err) {
      toast({
        title: "Assistant unavailable",
        description: err instanceof Error ? err.message : "Could not reach backend.",
        variant: "destructive",
      });
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (authMode === "local" && accessToken) {
      try {
        await api.clearChatHistory(accessToken);
      } catch {
        // ignore
      }
    } else if (authMode === "supabase" && user?.id && sessionId) {
      const supabase = createClient();
      await supabase.from("chat_sessions").delete().eq("id", sessionId);
    }
    setSessionId(null);
    setMessages([
      {
        id: "welcome-reset",
        role: "assistant",
        content: "Chat cleared. How can I help you stay safe online today?",
        responseType: "system-intro",
      },
    ]);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            {mode === "link" ? "Link Verification Assistant" : "Cyber Safety Assistant"}
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            {mode === "link"
              ? "Paste any URL and ask whether it looks trustworthy — get a structured domain & risk report."
              : "Ask cybersecurity questions in English, Telugu, Roman Telugu, or code-mixed text."}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl border border-border bg-card p-1">
            <button
              type="button"
              onClick={() => setMode("safety")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === "safety" ? "bg-cyan-500/20 text-cyan-300" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              Safety Chat
            </button>
            <button
              type="button"
              onClick={() => setMode("link")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === "link" ? "bg-cyan-500/20 text-cyan-300" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <Link2 className="h-3.5 w-3.5" />
              Link Mode
            </button>
          </div>
          <Select
            value={language}
            onChange={(e) => setLanguage(e.target.value as LanguageOption)}
            className="h-9 w-36 text-xs"
          >
            {LANGUAGE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </Select>
          <Button variant="ghost" size="sm" onClick={handleClear} title="Clear chat">
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {latestScanContext && (
        <div className="flex items-center gap-2 rounded-xl border border-cyan-500/25 bg-cyan-500/5 px-3.5 py-2 text-xs">
          <Sparkles className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
          <span>
            Context-aware: linked to your latest scan (
            <strong>{String(latestScanContext.risk_level ?? "")}</strong>
            {latestScanContext.scam_category ? ` — ${String(latestScanContext.scam_category)}` : ""}).
          </span>
        </div>
      )}

      <Card className="glass-panel flex flex-col h-[540px]">
        <CardContent className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.role === "assistant" && (
                <div className="h-8 w-8 rounded-full bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center shrink-0">
                  <Bot className="h-4 w-4 text-cyan-400" />
                </div>
              )}
              <div
                className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed space-y-2 ${
                  m.role === "user"
                    ? "bg-gradient-to-r from-cyan-500 to-teal-500 text-slate-950 font-medium"
                    : "bg-secondary/60 border border-border/70 text-foreground"
                }`}
              >
                <p className="whitespace-pre-wrap font-telugu">{m.content}</p>
                {m.linkReport && (
                  <div className="rounded-xl bg-navy-950/90 border border-border p-3 text-xs space-y-1.5 mt-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-bold text-cyan-300">
                        {m.linkReport.actual_domain}
                      </span>
                      <RiskBadge level={m.linkReport.risk_level} />
                    </div>
                    <p className="text-muted-foreground">
                      Reputation: {m.linkReport.reputation_status} · HTTPS: {m.linkReport.is_https ? "Yes" : "No"}
                    </p>
                  </div>
                )}
                {m.responseType === "local-safety-fallback" && (
                  <Badge variant="outline" className="text-[10px] py-0 px-2 opacity-75">
                    Transparent local safety fallback (no LLM key configured)
                  </Badge>
                )}
                {m.responseType === "llm" && (
                  <Badge variant="violet" className="text-[10px] py-0 px-2">
                    Generative AI response
                  </Badge>
                )}
              </div>
              {m.role === "user" && (
                <div className="h-8 w-8 rounded-full bg-secondary flex items-center justify-center shrink-0">
                  <User className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center">
                <Bot className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="rounded-2xl bg-secondary/60 border border-border px-4 py-2.5 text-xs text-muted-foreground flex items-center gap-2">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-cyan-400" />
                Analyzing your question...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </CardContent>

        {/* Suggested Prompts & Input */}
        <div className="border-t border-border/70 p-3 sm:p-4 space-y-3">
          <div className="flex gap-2 overflow-x-auto pb-1">
            {SUGGESTED_CHAT_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => sendMessage(q)}
                className="shrink-0 rounded-full border border-border bg-secondary/40 hover:border-cyan-500/40 px-3 py-1 text-xs transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex gap-2"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                mode === "link"
                  ? "Can I trust https://sbi.co.in.fake-login.com ?"
                  : "Ask about a message, OTP, link, or fraud reporting..."
              }
              className="h-11 font-telugu"
            />
            <Button type="submit" className="h-11 px-5" disabled={sending || !input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </div>
      </Card>

      <DisclaimerBanner compact />
    </div>
  );
}
