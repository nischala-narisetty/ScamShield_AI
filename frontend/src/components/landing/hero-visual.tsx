"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, Globe2, Link2, ShieldCheck } from "lucide-react";

export function HeroVisual() {
  return (
    <div className="relative w-full max-w-lg mx-auto h-[410px] sm:h-[440px] flex items-center justify-center">
      {/* Subtle orbital rings */}
      <motion.div
        animate={{ rotate: 360 }}
        transition={{ duration: 36, repeat: Infinity, ease: "linear" }}
        className="absolute h-72 w-72 sm:h-80 sm:w-80 rounded-full border border-dashed border-cyan-500/20"
      />
      <motion.div
        animate={{ rotate: -360 }}
        transition={{ duration: 48, repeat: Infinity, ease: "linear" }}
        className="absolute h-[350px] w-[350px] sm:h-[390px] sm:w-[390px] rounded-full border border-indigo-500/15"
      />

      {/* Ambient glow */}
      <div className="absolute h-56 w-56 rounded-full bg-cyan-500/15 blur-3xl animate-pulse-slow" />
      <div className="absolute h-44 w-44 translate-x-12 translate-y-10 rounded-full bg-violet-500/15 blur-3xl animate-pulse-slow" />

      {/* Central Animated Shield Card */}
      <div className="relative z-10 h-44 w-40 rounded-3xl border border-cyan-400/30 bg-gradient-to-b from-navy-800/95 to-navy-950/95 backdrop-blur-xl shadow-2xl shadow-cyan-500/20 flex flex-col items-center justify-center overflow-hidden">
        {/* Subtle scan line */}
        <div className="absolute inset-x-0 top-0 h-16 bg-gradient-to-b from-transparent via-cyan-400/20 to-transparent animate-scan-line" />
        <ShieldCheck className="h-16 w-16 text-cyan-400 drop-shadow-[0_0_18px_rgba(34,211,238,0.45)]" strokeWidth={1.6} />
        <span className="mt-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-cyan-300">
          Shield Active
        </span>
        <span className="mt-1 text-[10px] font-mono text-muted-foreground">
          TE · EN · CODE-MIX
        </span>
      </div>

      {/* Floating Card 1: Roman Telugu KYC Threat */}
      <motion.div
        animate={{ y: [0, -8, 0] }}
        transition={{ duration: 5.5, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-3 left-0 sm:-left-4 z-20 w-56 rounded-2xl border border-red-500/35 bg-card/90 backdrop-blur-xl p-3 shadow-xl"
      >
        <div className="flex items-center justify-between mb-1.5">
          <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-red-400 uppercase tracking-wider">
            <AlertTriangle className="h-3 w-3" />
            High Risk
          </span>
          <span className="text-[10px] font-mono text-muted-foreground">Roman TE</span>
        </div>
        <p className="text-[11px] text-foreground/90 leading-snug">
          &ldquo;Mee bank account ivala block avuthundi. OTP enter cheyyandi&rdquo;
        </p>
        <div className="mt-2 h-1.5 w-full rounded-full bg-secondary overflow-hidden">
          <div className="h-full w-[88%] rounded-full bg-gradient-to-r from-amber-500 to-red-500" />
        </div>
      </motion.div>

      {/* Floating Card 2: Lookalike Domain */}
      <motion.div
        animate={{ y: [0, 7, 0] }}
        transition={{ duration: 6.2, repeat: Infinity, ease: "easeInOut", delay: 0.6 }}
        className="absolute bottom-8 left-1 sm:-left-2 z-20 w-60 rounded-2xl border border-amber-500/35 bg-card/90 backdrop-blur-xl p-3 shadow-xl"
      >
        <div className="flex items-center gap-1.5 text-[10px] font-semibold text-amber-400 uppercase tracking-wider mb-1">
          <Link2 className="h-3 w-3" />
          Deceptive Subdomain
        </div>
        <p className="text-[11px] font-mono truncate text-foreground/90">
          sbi.co.in.<span className="text-red-400 font-bold">fake-login.com</span>
        </p>
        <p className="text-[10px] text-muted-foreground mt-1">
          Actual domain ≠ official SBI portal
        </p>
      </motion.div>

      {/* Floating Card 3: Telugu Legitimate Warning */}
      <motion.div
        animate={{ y: [0, -7, 0] }}
        transition={{ duration: 5.8, repeat: Infinity, ease: "easeInOut", delay: 1.1 }}
        className="absolute top-20 right-0 sm:-right-6 z-20 w-52 rounded-2xl border border-emerald-500/35 bg-card/90 backdrop-blur-xl p-3 shadow-xl"
      >
        <div className="flex items-center justify-between mb-1">
          <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-400 uppercase tracking-wider">
            <CheckCircle2 className="h-3 w-3" />
            Low Risk
          </span>
          <Globe2 className="h-3 w-3 text-cyan-400" />
        </div>
        <p className="text-[11px] font-telugu text-foreground/90 leading-snug">
          &ldquo;OTP ఎవరితోనూ పంచుకోకండి&rdquo;
        </p>
        <p className="text-[10px] text-muted-foreground mt-1">
          Safety advisory context recognized
        </p>
      </motion.div>

      {/* Subtle particle dots */}
      {[
        "top-8 right-12",
        "bottom-16 right-8",
        "top-40 left-6",
        "bottom-4 left-32",
      ].map((pos, idx) => (
        <span
          key={idx}
          className={`absolute ${pos} h-1.5 w-1.5 rounded-full bg-cyan-400/60 animate-ping`}
          style={{ animationDuration: `${3 + idx}s` }}
        />
      ))}
    </div>
  );
}
