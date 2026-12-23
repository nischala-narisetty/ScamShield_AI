import Link from "next/link";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Eye,
  FileSearch,
  Globe2,
  Languages,
  Link2,
  Lock,
  MessageSquareWarning,
  ScanSearch,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { BrandLogo } from "@/components/layout/brand-logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { HeroVisual } from "@/components/landing/hero-visual";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background bg-mesh-dark">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-background/75 backdrop-blur-xl">
        <div className="container flex h-16 items-center justify-between">
          <Link href="/">
            <BrandLogo />
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#problem" className="hover:text-foreground transition-colors">Problem</a>
            <a href="#how-it-works" className="hover:text-foreground transition-colors">How It Works</a>
            <a href="#features" className="hover:text-foreground transition-colors">Features</a>
            <a href="#languages" className="hover:text-foreground transition-colors">Telugu AI</a>
            <a href="#protect" className="hover:text-foreground transition-colors">Safety</a>
          </nav>
          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <Button asChild variant="ghost" size="sm" className="hidden sm:inline-flex">
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild size="sm">
              <Link href="/scanner">
                Scan Now
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        </div>
      </header>

      {/* HERO SECTION */}
      <section className="relative overflow-hidden border-b border-border/50">
        <div className="absolute inset-0 bg-cyber-grid opacity-50 pointer-events-none" />
        <div className="container relative py-16 lg:py-24 grid lg:grid-cols-2 gap-12 items-center">
          <div className="space-y-6">
            <Badge className="gap-1.5 py-1 px-3">
              <Sparkles className="h-3.5 w-3.5" />
              SCAMSHIELD AI · Regional Language Threat Intelligence
            </Badge>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-[1.08]">
              Detect the Scam{" "}
              <span className="text-gradient">Before It Detects You.</span>
            </h1>
            <p className="text-base sm:text-lg text-muted-foreground max-w-xl leading-relaxed">
              AI-powered protection against fraudulent messages, phishing links, and regional
              language scams. Understand threats in Telugu, English, and code-mixed communication.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Button asChild size="lg">
                <Link href="/scanner">
                  <ScanSearch className="h-5 w-5" />
                  Scan a Message
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <a href="#features">
                  Explore Cyber Protection
                  <ArrowRight className="h-4 w-4" />
                </a>
              </Button>
            </div>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-3 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Telugu Unicode &amp; Roman Telugu
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Evidence-Based Explanations
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Privacy-First Storage
              </span>
            </div>
          </div>

          <HeroVisual />
        </div>
      </section>

      {/* 1. THE PROBLEM */}
      <section id="problem" className="container py-20 space-y-10">
        <div className="max-w-2xl space-y-3">
          <Badge variant="danger">The Problem</Badge>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
            Scammers speak regional languages. Most filters don&apos;t.
          </h2>
          <p className="text-muted-foreground leading-relaxed">
            Fraudsters increasingly blend Telugu script, Romanized Telugu, slang, and English
            banking terms inside SMS and WhatsApp messages to evade standard English-only spam
            detectors and rush people into sharing OTPs or clicking lookalike links.
          </p>
        </div>
        <div className="grid md:grid-cols-3 gap-5">
          {[
            {
              icon: MessageSquareWarning,
              title: "Code-Mixed Evasion",
              desc: "Phrases like 'Mee account ivala block avuthundi' bypass traditional keyword rules built only for formal English.",
            },
            {
              icon: Link2,
              title: "Lookalike Banking Links",
              desc: "Subdomain tricks such as sbi.co.in.fake-login.com visually mimic trusted brands on small mobile screens.",
            },
            {
              icon: ShieldAlert,
              title: "Urgency & Fear Tactics",
              desc: "Fake KYC expirations, electricity disconnection threats, and UPI collect requests pressure users into acting without verifying.",
            },
          ].map((item) => (
            <Card key={item.title} className="glass-panel">
              <CardHeader>
                <div className="h-10 w-10 rounded-xl bg-red-500/10 border border-red-500/25 flex items-center justify-center mb-2">
                  <item.icon className="h-5 w-5 text-red-400" />
                </div>
                <CardTitle>{item.title}</CardTitle>
                <CardDescription>{item.desc}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      </section>

      {/* 2. HOW SCAMSHIELD AI WORKS */}
      <section id="how-it-works" className="border-y border-border/50 bg-card/30 py-20">
        <div className="container space-y-10">
          <div className="text-center max-w-2xl mx-auto space-y-3">
            <Badge>How It Works</Badge>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
              A transparent 4-stage threat pipeline
            </h2>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[
              { step: "01", title: "Normalize & Detect", desc: "Cleans Unicode obfuscation, preserves Telugu script, extracts URLs, and detects EN / TE / Roman TE / Code-Mixed." },
              { step: "02", title: "ML + Rule Analysis", desc: "Combines TF-IDF (word + char n-grams) Logistic Regression with our bilingual scam indicator engine." },
              { step: "03", title: "URL & Brand Check", desc: "Extracts the true registered domain, detects lookalikes, and queries Safe Browsing when configured." },
              { step: "04", title: "Explain & Protect", desc: "Highlights exact risky phrases, names manipulation tactics, and gives actionable guidance in English & Telugu." },
            ].map((s) => (
              <Card key={s.step} className="relative overflow-hidden">
                <CardHeader>
                  <span className="font-mono text-2xl font-bold text-cyan-400/80">{s.step}</span>
                  <CardTitle className="text-base">{s.title}</CardTitle>
                  <CardDescription className="text-xs">{s.desc}</CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* 3. AI-POWERED FEATURES */}
      <section id="features" className="container py-20 space-y-10">
        <div className="max-w-2xl space-y-3">
          <Badge variant="violet">AI-Powered Features</Badge>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
            Built for real-world cyber safety decisions
          </h2>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[
            { icon: ScanSearch, title: "AI Message Scanner", desc: "Detects scam intent, manipulation tactics, risk score, and exact evidence phrases across 13+ fraud categories." },
            { icon: Link2, title: "Link Trust Analyzer", desc: "Static domain parsing, deceptive subdomain detection, shortener alerts, HTTPS context, and Safe Browsing hook." },
            { icon: ShieldAlert, title: "Ask Before You Click", desc: "Fuses both message text and URL risk into one clear decision banner before you interact." },
            { icon: Bot, title: "Cyber Safety Assistant", desc: "Multilingual safety guidance and Link Verification mode with transparent LLM/local fallback." },
            { icon: FileSearch, title: "Explainable Evidence", desc: "Every warning links back to actual words in the submitted message, with optional Telugu explanations." },
            { icon: Lock, title: "Private History & Reports", desc: "Supabase Auth + Row Level Security, CSV/PDF export, and opt-out of storing raw message text." },
          ].map((f) => (
            <Card key={f.title} className="hover:border-cyan-500/40 transition-colors">
              <CardHeader>
                <div className="h-10 w-10 rounded-xl bg-cyan-500/10 border border-cyan-500/25 flex items-center justify-center mb-2">
                  <f.icon className="h-5 w-5 text-cyan-400" />
                </div>
                <CardTitle className="text-base">{f.title}</CardTitle>
                <CardDescription>{f.desc}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      </section>

      {/* 4. TELUGU & CODE-MIXED INTELLIGENCE */}
      <section id="languages" className="border-y border-border/50 bg-card/30 py-20">
        <div className="container grid lg:grid-cols-2 gap-10 items-center">
          <div className="space-y-4">
            <Badge>
              <Languages className="h-3.5 w-3.5 mr-1" />
              Language Intelligence
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight">
              Built for Telugu, Roman Telugu, and Code-Mixed text
            </h2>
            <p className="text-muted-foreground leading-relaxed">
              Our preprocessing keeps Telugu Unicode combining characters intact, normalizes
              common SMS spelling variations, and distinguishes malicious OTP requests from genuine
              bank safety advisories like &ldquo;OTP ఎవరితోనూ పంచుకోకండి&rdquo;.
            </p>
            <Button asChild variant="outline">
              <Link href="/scanner">Try a Telugu Example</Link>
            </Button>
          </div>
          <div className="space-y-3">
            {[
              { lang: "Telugu Script", badge: "HIGH RISK", variant: "danger" as const, text: "మీ బ్యాంక్ ఖాతా ఈరోజే బ్లాక్ అవుతుంది. KYC అప్‌డేట్ చేసి OTP నమోదు చేయండి." },
              { lang: "Roman Telugu", badge: "HIGH RISK", variant: "danger" as const, text: "Mee PhonePe lo 5000 cashback vachindi. Receive avvalante UPI PIN enter cheyyandi." },
              { lang: "Code-Mixed", badge: "LOW RISK", variant: "safe" as const, text: "Safety tip: మీ OTP, PIN లేదా CVV ఎవరికీ share చేయకండి." },
            ].map((sample) => (
              <Card key={sample.lang} className="glass-panel">
                <CardContent className="p-4 flex flex-col gap-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-muted-foreground">{sample.lang}</span>
                    <Badge variant={sample.variant}>{sample.badge}</Badge>
                  </div>
                  <p className="text-sm font-telugu leading-relaxed">{sample.text}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* 5 & 6. LINK ANALYZER & CYBER SAFETY ASSISTANT */}
      <section className="container py-20 grid md:grid-cols-2 gap-6">
        <Card className="glass-panel cyber-glow">
          <CardHeader>
            <Badge className="w-fit mb-2">Link Trust Analyzer</Badge>
            <CardTitle className="text-2xl">Expose deceptive domains instantly</CardTitle>
            <CardDescription>
              Paste suspicious URLs to reveal the true registered domain, raw IP tricks, shortened
              links, unusual ports, and brand impersonation clues without opening the page.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="rounded-xl bg-navy-950/90 border border-border p-4 font-mono text-xs space-y-2">
              <div className="text-muted-foreground">Input URL</div>
              <div className="break-all">https://sbi.co.in.<span className="text-red-400">fake-login.com</span>/kyc</div>
              <div className="pt-2 border-t border-border/60 text-amber-300">
                Actual registered domain: fake-login.com
              </div>
              <div className="text-muted-foreground">
                Note: HTTPS encrypts transit but does not prove affiliation with SBI.
              </div>
            </div>
            <Button asChild className="mt-5" variant="outline">
              <Link href="/link-analyzer">Open Link Analyzer</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="glass-panel">
          <CardHeader>
            <Badge variant="violet" className="w-fit mb-2">Cyber Safety Assistant</Badge>
            <CardTitle className="text-2xl">Guided help when you need it most</CardTitle>
            <CardDescription>
              Ask questions in English, Telugu, or Roman Telugu — including &ldquo;Naku OTP adigaru,
              em cheyyali?&rdquo; or &ldquo;I lost money to a scam. What should I do?&rdquo;
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="rounded-xl bg-secondary/50 p-3 text-xs">
              <span className="font-semibold text-cyan-400">User:</span> I clicked a suspicious link. What should I do?
            </div>
            <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/20 p-3 text-xs leading-relaxed">
              <span className="font-semibold text-cyan-300">Assistant:</span> Close the tab immediately,
              do not install APKs, reset passwords if entered, and if financial fraud occurred call{" "}
              <strong>1930</strong> or visit <strong>cybercrime.gov.in</strong>.
            </div>
            <Button asChild variant="outline">
              <Link href="/assistant">Open Safety Assistant</Link>
            </Button>
          </CardContent>
        </Card>
      </section>

      {/* 7. HOW WE PROTECT USERS & 8. PROJECT IMPACT */}
      <section id="protect" className="border-t border-border/50 bg-card/30 py-20">
        <div className="container grid md:grid-cols-2 gap-10">
          <div className="space-y-4">
            <Badge variant="safe">How We Protect Users</Badge>
            <h2 className="text-2xl sm:text-3xl font-bold">Security &amp; privacy by design</h2>
            <ul className="space-y-3 text-sm text-muted-foreground">
              {[
                { icon: Lock, text: "Supabase Auth & PostgreSQL Row Level Security isolate every user's data." },
                { icon: Eye, text: "Optional privacy mode saves analysis results without storing raw message text." },
                { icon: Shield, text: "Never requests OTPs, passwords, bank account numbers, or Aadhaar numbers." },
                { icon: Globe2, text: "SSRF-guarded URL handling and server-side API key protection." },
              ].map((row) => (
                <li key={row.text} className="flex items-start gap-2.5">
                  <row.icon className="h-4 w-4 text-emerald-400 mt-0.5 shrink-0" />
                  <span>{row.text}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-4">
            <Badge>Project Impact</Badge>
            <h2 className="text-2xl sm:text-3xl font-bold">Empowering regional digital safety</h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              ScamShield AI is built as a hackathon prototype focused on bridging the language gap
              in consumer cybersecurity across Telugu-speaking communities — helping students,
              families, and senior citizens pause, understand, and verify before clicking or paying.
            </p>
            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="rounded-xl border border-border bg-card/80 p-4">
                <Users className="h-5 w-5 text-cyan-400 mb-1.5" />
                <p className="text-sm font-semibold">4 Script/Lang Modes</p>
                <p className="text-xs text-muted-foreground">EN, TE, Roman TE, Mixed</p>
              </div>
              <div className="rounded-xl border border-border bg-card/80 p-4">
                <ShieldCheck className="h-5 w-5 text-emerald-400 mb-1.5" />
                <p className="text-sm font-semibold">13+ Scam Intents</p>
                <p className="text-xs text-muted-foreground">KYC, UPI, OTP, Jobs &amp; more</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 9. FOOTER */}
      <footer className="border-t border-border/60 py-10">
        <div className="container space-y-6">
          <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-4 text-xs text-muted-foreground leading-relaxed">
            <strong className="text-foreground">Important Disclaimer:</strong> ScamShield AI is an
            educational and cybersecurity assistance prototype. It cannot guarantee that any message,
            phone call, or URL is completely safe or completely fraudulent. Always verify sensitive
            requests through official channels. In India, report active financial cybercrime by
            calling <strong className="text-foreground">1930</strong> or visiting{" "}
            <strong className="text-foreground">cybercrime.gov.in</strong>.
          </div>
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-muted-foreground">
            <BrandLogo compact />
            <p>ScamShield AI — Regional Language Scam Intelligence &amp; Cyber Safety Platform</p>
            <div className="flex gap-4">
              <Link href="/scanner" className="hover:text-foreground">Scanner</Link>
              <Link href="/link-analyzer" className="hover:text-foreground">Link Analyzer</Link>
              <Link href="/assistant" className="hover:text-foreground">Assistant</Link>
              <Link href="/register" className="hover:text-foreground">Get Started</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
