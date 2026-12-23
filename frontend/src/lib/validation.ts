import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
});

export const registerSchema = z.object({
  full_name: z.string().trim().min(2, "Enter your full name.").max(120),
  email: z.string().email("Enter a valid email address."),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters.")
    .regex(/[A-Za-z]/, "Include at least one letter.")
    .regex(/[0-9]/, "Include at least one number."),
  preferred_language: z.enum(["auto", "en", "te", "roman-te", "code-mixed"]).default("auto"),
  age_range: z.string().optional(),
  occupation_category: z.string().optional(),
});

export const forgotPasswordSchema = z.object({
  email: z.string().email("Enter a valid email address."),
});

export const resetPasswordSchema = z
  .object({
    password: z.string().min(8, "Password must be at least 8 characters."),
    confirmPassword: z.string(),
  })
  .refine((d) => d.password === d.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const profileSchema = z.object({
  full_name: z.string().trim().min(2, "Name must be at least 2 characters.").max(120),
  preferred_language: z.enum(["auto", "en", "te", "roman-te", "code-mixed"]),
  age_range: z.string().optional().nullable(),
  occupation_category: z.string().optional().nullable(),
  avatar_url: z.string().url("Enter a valid URL").or(z.literal("")).optional().nullable(),
});

export const messageScanSchema = z.object({
  message: z.string().trim().min(3, "Paste a message with at least 3 characters.").max(4000),
  language: z.enum(["auto", "en", "te", "roman-te", "code-mixed"]).default("auto"),
  store_history: z.boolean().default(true),
});

export const urlScanSchema = z.object({
  url: z.string().trim().min(4, "Paste a valid URL or domain.").max(2048),
  store_history: z.boolean().default(true),
});

export const combinedScanSchema = z.object({
  message: z.string().trim().min(3, "Enter a message to analyze.").max(4000),
  url: z.string().trim().max(2048).optional(),
  language: z.enum(["auto", "en", "te", "roman-te", "code-mixed"]).default("auto"),
  store_history: z.boolean().default(true),
});
