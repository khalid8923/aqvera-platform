"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthContext";
import { Button, type ButtonSize, type ButtonVariant } from "@/components/Button";
import { MessageIcon } from "@/components/Icons";

export function StartConversationButton({
  label = "New conversation",
  variant = "secondary",
  size = "md",
  className,
  fullWidth = false,
  onError,
}: {
  label?: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
  fullWidth?: boolean;
  onError?: (message: string) => void;
}) {
  const { apiFetch, isAuthenticated, retryDemoSession } = useAuth();
  const router = useRouter();
  const [loading, setLoading] = useState(false);

  async function handleClick() {
    setLoading(true);
    if (!isAuthenticated) {
      await retryDemoSession();
    }

    try {
      const res = await apiFetch("/api/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "New conversation", course_id: null }),
      });
      if (!res.ok) throw new Error("Could not start a conversation. Please try again.");
      const conversation = await res.json();
      router.push(`/chat/${conversation.id}`);
    } catch (error) {
      onError?.(error instanceof Error ? error.message : "Could not start a conversation.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Button
      variant={variant}
      size={size}
      onClick={handleClick}
      loading={loading}
      className={fullWidth ? `w-full ${className ?? ""}` : className}
    >
      {!loading ? <MessageIcon size={17} /> : null}
      {label}
    </Button>
  );
}
