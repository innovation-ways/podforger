"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

/**
 * FAQ data for pricing page
 */
const faqs = [
  {
    id: "upgrade-downgrade",
    question: "Can I upgrade or downgrade my plan anytime?",
    answer:
      "Yes! You can upgrade to Pro at any time and start using premium features immediately. If you downgrade, your oldest podcasts may be marked as read-only if you exceed the Free tier limit (3 podcasts).",
  },
  {
    id: "downgrade-impact",
    question: "What happens to my podcasts if I downgrade from Pro to Free?",
    answer:
      "If you have more than 3 podcasts (Free tier limit), your oldest podcasts will be marked as read-only. You can still listen to them, but you won't be able to edit or generate new episodes. Public podcasts exceeding the limit will be automatically unpublished.",
  },
  {
    id: "additional-minutes",
    question: "Can I purchase additional minutes beyond my monthly quota?",
    answer:
      "Yes! A la carte minutes are available for purchase. When you have a la carte minutes, you can generate episodes longer than your tier's max duration (e.g., 30-minute episodes on Free tier). However, you still can't exceed the max podcasts limit.",
  },
  {
    id: "billing",
    question: "How does billing work?",
    answer:
      "Billing is anniversary-based. Your billing cycle starts on the day you subscribe and renews monthly on the same date. For example, if you subscribe on January 15th, you'll be billed on the 15th of each month.",
  },
  {
    id: "price-guarantee",
    question: "Will my price change if PodForger raises prices?",
    answer:
      "No! Existing subscribers are grandfathered at their original price. If we raise prices in the future, your subscription will remain at the price you signed up for, as long as you maintain an active subscription.",
  },
  {
    id: "free-trial",
    question: "Is there a free trial for Pro?",
    answer:
      "We're considering adding a free trial in the future. For now, you can start with the Free tier and upgrade to Pro when you're ready to unlock advanced features.",
  },
  {
    id: "retention",
    question: "How long is my audio retained?",
    answer:
      "Free tier users get 60 days of audio retention. Pro users get 1 year. After the retention period, audio files are deleted to save storage costs. Episode metadata (transcripts, descriptions) is retained indefinitely.",
  },
];

/**
 * Pricing FAQ section
 *
 * Displays frequently asked questions about pricing and billing
 * Uses shadcn/ui Accordion component for accessible, animated interactions
 *
 * @example
 * <PricingFAQ />
 */
export function PricingFAQ() {
  return (
    <div>
      <h2 className="text-3xl font-bold text-center mb-8">
        Frequently Asked Questions
      </h2>
      <Accordion type="single" collapsible className="w-full">
        {faqs.map((faq) => (
          <AccordionItem key={faq.id} value={faq.id}>
            <AccordionTrigger className="text-left font-medium">
              {faq.question}
            </AccordionTrigger>
            <AccordionContent className="text-muted-foreground">
              {faq.answer}
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </div>
  );
}
