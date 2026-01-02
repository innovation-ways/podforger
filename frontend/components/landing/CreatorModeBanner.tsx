"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { submitFeedback } from "@/lib/api/feedback";
import { Pencil, Sparkles } from "lucide-react";

interface CreatorModeBannerProps {
  className?: string;
}

export function CreatorModeBanner({ className }: CreatorModeBannerProps) {
  const [email, setEmail] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!email || !email.includes("@")) {
      toast.error("Please enter a valid email address");
      return;
    }

    setIsSubmitting(true);

    try {
      await submitFeedback({
        feedbackType: "creator_alert",
        message: `Creator Mode notification signup: ${email}`,
        email: email,
      });
      toast.success("You're on the list! We'll notify you when Creator Mode launches.");
      setEmail("");
      setShowModal(false);
    } catch (error) {
      console.error("Failed to submit creator mode signup:", error);
      toast.error("Something went wrong. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section
      className={cn("py-12 bg-muted/50", className)}
      data-testid="creator-mode-banner"
    >
      <div className="container mx-auto px-4">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6 max-w-4xl mx-auto">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center flex-shrink-0">
              <Pencil className="w-6 h-6 text-primary" />
            </div>
            <div>
              <h3 className="text-xl font-semibold flex items-center gap-2">
                <span>Creator Mode Coming Soon</span>
                <Sparkles className="w-4 h-4 text-primary" />
              </h3>
              <p className="text-muted-foreground mt-1">
                Full editorial control. Edit scripts, curate stories, publish anywhere.
              </p>
            </div>
          </div>
          <Button
            onClick={() => setShowModal(true)}
            variant="default"
            className="whitespace-nowrap bg-primary hover:bg-primary/90 text-primary-foreground"
            data-testid="creator-mode-notify-button"
          >
            Notify Me
          </Button>
        </div>
      </div>

      {/* Email Capture Modal */}
      <Dialog open={showModal} onOpenChange={setShowModal}>
        <DialogContent className="sm:max-w-md" data-testid="creator-mode-modal">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Pencil className="w-5 h-5 text-primary" />
              Get Notified
            </DialogTitle>
            <DialogDescription>
              Be the first to know when Creator Mode launches. We&apos;ll send you an email
              when it&apos;s ready.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="space-y-4 mt-4">
            <Input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              disabled={isSubmitting}
              aria-label="Email address"
              data-testid="creator-mode-email-input"
            />
            <div className="flex gap-2 justify-end">
              <Button
                type="button"
                variant="ghost"
                onClick={() => setShowModal(false)}
                disabled={isSubmitting}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={isSubmitting}
                data-testid="creator-mode-submit-button"
              >
                {isSubmitting ? "Submitting..." : "Notify Me"}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </section>
  );
}
