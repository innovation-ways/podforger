import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { CheckIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface PricingTier {
  id: string;
  name: string;
  price: string;
  description: string;
  features: string[];
  cta_text: string;
  cta_href: string;
  highlighted?: boolean;
}

const PRICING_TIERS: PricingTier[] = [
  {
    id: "free",
    name: "Free",
    price: "$0",
    description: "Perfect for trying out PodForger",
    features: [
      "1 podcast",
      "5 episodes per month",
      "2 AI casters",
      "Basic voice options",
      "Community support",
    ],
    cta_text: "Start Free",
    cta_href: "/register",
  },
  {
    id: "pro",
    name: "Pro",
    price: "$19",
    description: "For serious podcast creators",
    features: [
      "Unlimited podcasts",
      "100 episodes per month",
      "10 AI casters",
      "Premium voice options",
      "Custom RSS feeds",
      "Priority support",
    ],
    cta_text: "Start Pro Trial",
    cta_href: "/register?plan=pro",
    highlighted: true,
  },
  {
    id: "enterprise",
    name: "Enterprise",
    price: "Custom",
    description: "For teams and organizations",
    features: [
      "Everything in Pro",
      "Unlimited episodes",
      "Unlimited AI casters",
      "Custom voice cloning",
      "White-label options",
      "Dedicated support",
      "SLA guarantee",
    ],
    cta_text: "Contact Sales",
    cta_href: "/contact",
  },
];

interface PricingSectionProps {
  className?: string;
}

export function PricingSection({ className }: PricingSectionProps) {
  return (
    <section className={cn("py-16 px-4 md:py-24", className)} id="pricing">
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Simple, Transparent Pricing
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Choose the plan that fits your needs
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {PRICING_TIERS.map((tier) => (
            <Card
              key={tier.id}
              className={cn(
                "relative",
                tier.highlighted && "border-purple-500 dark:border-purple-400 shadow-lg scale-105"
              )}
              data-testid="pricing-card"
              data-highlighted={tier.highlighted ? "true" : "false"}
            >
              {tier.highlighted && (
                <div className="absolute -top-4 left-1/2 -translate-x-1/2 px-4 py-1 bg-purple-600 dark:bg-purple-500 text-white text-sm font-semibold rounded-full">
                  Most Popular
                </div>
              )}

              <CardHeader className="text-center">
                <CardTitle className="text-2xl">{tier.name}</CardTitle>
                <div className="mt-4">
                  <span className="text-4xl font-bold">{tier.price}</span>
                  {tier.price !== "Custom" && <span className="text-gray-600 dark:text-gray-400">/month</span>}
                </div>
                <CardDescription className="mt-2">{tier.description}</CardDescription>
              </CardHeader>

              <CardContent>
                <ul className="space-y-3">
                  {tier.features.map((feature, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <CheckIcon className="w-5 h-5 text-green-600 dark:text-green-400 shrink-0 mt-0.5" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>

              <CardFooter>
                <Button
                  className="w-full"
                  variant={tier.highlighted ? "default" : "outline"}
                  size="lg"
                  asChild
                >
                  <Link href={tier.cta_href}>{tier.cta_text}</Link>
                </Button>
              </CardFooter>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
