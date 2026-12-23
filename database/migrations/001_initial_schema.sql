-- ==============================================================================
-- ScamShield AI - Supabase PostgreSQL Schema & Row Level Security Policies
-- Regional Language Scam Intelligence & Cyber Safety Platform
-- Run this in the Supabase SQL Editor or via Supabase CLI migrations.
-- ==============================================================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ------------------------------------------------------------------------------
-- Utility function: automatically update updated_at timestamps
-- ------------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- ------------------------------------------------------------------------------
-- A. profiles (1-to-1 with auth.users)
-- Collects only non-sensitive cybersecurity preference data.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL DEFAULT 'User',
    avatar_url TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'auto'
        CHECK (preferred_language IN ('auto', 'en', 'te', 'roman-te', 'code-mixed')),
    age_range TEXT
        CHECK (age_range IS NULL OR age_range IN ('13-17', '18-24', '25-34', '35-44', '45-54', '55-64', '65+')),
    occupation_category TEXT
        CHECK (occupation_category IS NULL OR occupation_category IN (
            'student', 'salaried_employee', 'business_owner', 'homemaker',
            'retired', 'freelancer', 'public_sector', 'other'
        )),
    theme TEXT NOT NULL DEFAULT 'dark'
        CHECK (theme IN ('dark', 'light', 'system')),
    store_raw_messages BOOLEAN NOT NULL DEFAULT TRUE,
    email_notifications BOOLEAN NOT NULL DEFAULT TRUE,
    safety_alerts BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER profiles_set_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Automatically provision a profile row on Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_full_name TEXT;
    v_pref_lang TEXT;
    v_age_range TEXT;
    v_occupation TEXT;
BEGIN
    v_full_name := COALESCE(NULLIF(TRIM(NEW.raw_user_meta_data->>'full_name'), ''), split_part(COALESCE(NEW.email, 'User'), '@', 1));
    v_pref_lang := COALESCE(NEW.raw_user_meta_data->>'preferred_language', 'auto');
    IF v_pref_lang NOT IN ('auto', 'en', 'te', 'roman-te', 'code-mixed') THEN
        v_pref_lang := 'auto';
    END IF;
    v_age_range := NULLIF(NEW.raw_user_meta_data->>'age_range', '');
    v_occupation := NULLIF(NEW.raw_user_meta_data->>'occupation_category', '');

    INSERT INTO public.profiles (id, full_name, preferred_language, age_range, occupation_category)
    VALUES (NEW.id, v_full_name, v_pref_lang, v_age_range, v_occupation)
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- ------------------------------------------------------------------------------
-- B. scans (message, url, and combined analyses)
-- message_text & url are nullable so users can opt out of storing raw content.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    scan_type TEXT NOT NULL CHECK (scan_type IN ('message', 'url', 'combined')),
    message_text TEXT,
    url TEXT,
    raw_content_stored BOOLEAN NOT NULL DEFAULT TRUE,
    detected_language TEXT NOT NULL DEFAULT 'unknown',
    classification TEXT NOT NULL,
    risk_level TEXT NOT NULL CHECK (risk_level IN ('LOW RISK', 'SUSPICIOUS', 'HIGH RISK')),
    risk_score NUMERIC(5,2) NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    model_confidence NUMERIC(5,4) CHECK (model_confidence IS NULL OR (model_confidence >= 0 AND model_confidence <= 1)),
    scam_category TEXT NOT NULL DEFAULT 'None detected',
    detected_tactics JSONB NOT NULL DEFAULT '[]'::jsonb,
    indicators JSONB NOT NULL DEFAULT '[]'::jsonb,
    explanation TEXT NOT NULL,
    explanation_te TEXT,
    recommended_action TEXT NOT NULL,
    recommended_action_te TEXT,
    model_version TEXT NOT NULL DEFAULT 'rule-engine-v1',
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scans_user_created ON public.scans (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scans_user_risk ON public.scans (user_id, risk_level);
CREATE INDEX IF NOT EXISTS idx_scans_user_type ON public.scans (user_id, scan_type);
CREATE INDEX IF NOT EXISTS idx_scans_user_category ON public.scans (user_id, scam_category);

-- ------------------------------------------------------------------------------
-- C. chat_sessions
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT 'Cyber Safety Chat',
    mode TEXT NOT NULL DEFAULT 'safety' CHECK (mode IN ('safety', 'link')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_updated ON public.chat_sessions (user_id, updated_at DESC);

CREATE TRIGGER chat_sessions_set_updated_at
    BEFORE UPDATE ON public.chat_sessions
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ------------------------------------------------------------------------------
-- D. chat_messages
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES public.chat_sessions(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    response_type TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session_created ON public.chat_messages (session_id, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_chat_messages_user ON public.chat_messages (user_id);

-- ------------------------------------------------------------------------------
-- E. feedback (optional user corrections - never used for training without consent)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    scan_id UUID REFERENCES public.scans(id) ON DELETE SET NULL,
    feedback_type TEXT NOT NULL CHECK (feedback_type IN ('false_positive', 'false_negative', 'helpful', 'issue', 'other')),
    corrected_label TEXT CHECK (corrected_label IS NULL OR corrected_label IN ('scam', 'suspicious', 'legitimate')),
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_feedback_user_created ON public.feedback (user_id, created_at DESC);

-- ------------------------------------------------------------------------------
-- F. saved_reports
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.saved_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL REFERENCES public.scans(id) ON DELETE CASCADE,
    report_title TEXT NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_saved_reports_user_created ON public.saved_reports (user_id, created_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS idx_saved_reports_user_scan ON public.saved_reports (user_id, scan_id);

-- ==============================================================================
-- ROW LEVEL SECURITY (RLS)
-- Users can strictly read, insert, update, and delete ONLY their own records.
-- ==============================================================================
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scans ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.saved_reports ENABLE ROW LEVEL SECURITY;

-- profiles policies
CREATE POLICY "profiles_select_own" ON public.profiles
    FOR SELECT USING (auth.uid() = id);
CREATE POLICY "profiles_insert_own" ON public.profiles
    FOR INSERT WITH CHECK (auth.uid() = id);
CREATE POLICY "profiles_update_own" ON public.profiles
    FOR UPDATE USING (auth.uid() = id) WITH CHECK (auth.uid() = id);
CREATE POLICY "profiles_delete_own" ON public.profiles
    FOR DELETE USING (auth.uid() = id);

-- scans policies
CREATE POLICY "scans_select_own" ON public.scans
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "scans_insert_own" ON public.scans
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "scans_update_own" ON public.scans
    FOR UPDATE USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY "scans_delete_own" ON public.scans
    FOR DELETE USING (auth.uid() = user_id);

-- chat_sessions policies
CREATE POLICY "chat_sessions_select_own" ON public.chat_sessions
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "chat_sessions_insert_own" ON public.chat_sessions
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "chat_sessions_update_own" ON public.chat_sessions
    FOR UPDATE USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY "chat_sessions_delete_own" ON public.chat_sessions
    FOR DELETE USING (auth.uid() = user_id);

-- chat_messages policies (also ensure session belongs to the same user)
CREATE POLICY "chat_messages_select_own" ON public.chat_messages
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "chat_messages_insert_own" ON public.chat_messages
    FOR INSERT WITH CHECK (
        auth.uid() = user_id
        AND EXISTS (
            SELECT 1 FROM public.chat_sessions s
            WHERE s.id = session_id AND s.user_id = auth.uid()
        )
    );
CREATE POLICY "chat_messages_delete_own" ON public.chat_messages
    FOR DELETE USING (auth.uid() = user_id);

-- feedback policies
CREATE POLICY "feedback_select_own" ON public.feedback
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "feedback_insert_own" ON public.feedback
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "feedback_delete_own" ON public.feedback
    FOR DELETE USING (auth.uid() = user_id);

-- saved_reports policies (also ensure scan belongs to the same user)
CREATE POLICY "saved_reports_select_own" ON public.saved_reports
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "saved_reports_insert_own" ON public.saved_reports
    FOR INSERT WITH CHECK (
        auth.uid() = user_id
        AND EXISTS (
            SELECT 1 FROM public.scans sc
            WHERE sc.id = scan_id AND sc.user_id = auth.uid()
        )
    );
CREATE POLICY "saved_reports_update_own" ON public.saved_reports
    FOR UPDATE USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY "saved_reports_delete_own" ON public.saved_reports
    FOR DELETE USING (auth.uid() = user_id);
