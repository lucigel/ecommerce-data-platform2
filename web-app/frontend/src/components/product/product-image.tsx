"use client";

import { useState } from "react";

import { productVisual } from "@/lib/product-image";
import type { Product } from "@/lib/types";
import { cn } from "@/lib/utils";

interface Props {
  product: Pick<Product, "name" | "category">;
  className?: string;
  priority?: boolean;
}

// Renders a category-appropriate photo on top of an always-visible gradient.
// If the photo fails to load, the gradient + emoji remain — never a blank box.
export function ProductImage({ product, className, priority }: Props) {
  const { image, gradient, emoji } = productVisual(product);
  const [failed, setFailed] = useState(false);

  return (
    <div
      className={cn(
        "relative flex h-full w-full items-center justify-center overflow-hidden bg-gradient-to-br",
        gradient,
        className,
      )}
    >
      <span className="pointer-events-none absolute text-6xl opacity-30 drop-shadow">{emoji}</span>
      {!failed && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={image}
          alt={product.name}
          loading={priority ? "eager" : "lazy"}
          onError={() => setFailed(true)}
          className="relative h-full w-full object-cover transition duration-300"
        />
      )}
    </div>
  );
}
