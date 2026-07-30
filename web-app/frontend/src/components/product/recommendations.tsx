"use client";

import { useQuery } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";

import { ProductCard, ProductGridSkeleton } from "@/components/product/product-card";
import { api } from "@/lib/api";
import { trackEvent } from "@/lib/session";
import { useAuth } from "@/store/auth";

// "Gợi ý cho bạn" — personalized recommendations (Claude when a key is set,
// heuristic fallback otherwise). Only fetched for signed-in users.
export function Recommendations() {
  const user = useAuth((s) => s.user);

  const { data, isLoading } = useQuery({
    queryKey: ["recommendations"],
    queryFn: api.getRecommendations,
    enabled: !!user,
    staleTime: 5 * 60_000,
  });

  if (!user) return null;

  const onView = (productId: string) => {
    if (data?.recommendation_id) {
      api
        .clickRecommendation(data.recommendation_id, productId)
        .catch(() => {});
    }
    trackEvent("recommendation_click", {
      recommendation_id: data?.recommendation_id,
      product_id: productId,
      model_version: data?.model_version,
    });
  };

  return (
    <section>
      <div className="mb-5 flex items-end justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <Sparkles className="h-5 w-5 text-brand-600" /> Gợi ý cho bạn
          </h2>
          <p className="text-sm text-slate-500">
            {data?.reasoning ?? "Personalized picks based on your activity"}
            {data?.source === "claude" && (
              <span className="ml-2 rounded-full bg-brand-50 px-2 py-0.5 text-xs font-medium text-brand-700">
                AI
              </span>
            )}
          </p>
        </div>
      </div>

      {isLoading ? (
        <ProductGridSkeleton count={4} />
      ) : data && data.products.length > 0 ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {data.products.slice(0, 8).map((p) => (
            <ProductCard key={p.id} product={p} onView={onView} />
          ))}
        </div>
      ) : null}
    </section>
  );
}
