// Category-aware product visuals.
//
// The seed data uses random picsum photos that don't match the product, so we
// derive a category-appropriate real image + a gradient/emoji fallback on the
// frontend instead. The gradient always renders (even before/without the photo),
// so a card is never visually empty.

import type { Product } from "./types";

export interface ProductVisual {
  image: string; // real photo (Unsplash CDN)
  gradient: string; // Tailwind gradient classes (always-visible backdrop)
  emoji: string; // fallback glyph
}

interface CategoryVisual {
  keywords: string[];
  photoId: string;
  gradient: string;
  emoji: string;
}

// Ordered most-specific first; matched against category name + product name.
const CATEGORY_VISUALS: CategoryVisual[] = [
  { keywords: ["smartphone", "phone", "iphone", "galaxy", "pixel"], photoId: "1511707171634-5f897ff02aa9", gradient: "from-slate-700 to-slate-900", emoji: "📱" },
  { keywords: ["laptop", "macbook", "thinkpad", "xps", "notebook"], photoId: "1496181133206-80ce9b88a853", gradient: "from-zinc-600 to-zinc-800", emoji: "💻" },
  { keywords: ["audio", "headphone", "airpods", "speaker", "sound", "buds"], photoId: "1505740420928-5e560c06d30e", gradient: "from-rose-500 to-pink-700", emoji: "🎧" },
  { keywords: ["tablet", "ipad", "tab "], photoId: "1544244015-0df4b3ffc6b0", gradient: "from-sky-500 to-blue-700", emoji: "📲" },
  { keywords: ["men", "shirt", "chino", "suit", "jacket"], photoId: "1516257984-b1b4d707412e", gradient: "from-amber-500 to-orange-700", emoji: "👔" },
  { keywords: ["women", "dress", "jeans", "cashmere", "trench", "legging"], photoId: "1483985988355-763728e1935b", gradient: "from-fuchsia-500 to-purple-700", emoji: "👗" },
  { keywords: ["shoe", "sneaker", "boot", "nike", "adidas", "sandal"], photoId: "1542291026-7eec264c27ff", gradient: "from-red-500 to-rose-700", emoji: "👟" },
  { keywords: ["furniture", "chair", "desk", "sofa", "bed", "shelf"], photoId: "1555041469-a586c61ea9bc", gradient: "from-teal-500 to-emerald-700", emoji: "🛋️" },
  { keywords: ["kitchen", "fryer", "mixer", "blender", "cooker", "espresso", "barista"], photoId: "1556909212-d5b604d0c90d", gradient: "from-lime-500 to-green-700", emoji: "🍳" },
  { keywords: ["book", "data", "code", "system", "python"], photoId: "1512820790803-83ca734da794", gradient: "from-indigo-500 to-violet-700", emoji: "📚" },
  { keywords: ["sport", "outdoor", "yoga", "band", "watch", "tent", "backpack", "dumbbell"], photoId: "1517649763962-0c623066013b", gradient: "from-cyan-500 to-teal-700", emoji: "🏕️" },
  { keywords: ["electronic"], photoId: "1498049794561-7780e7231661", gradient: "from-blue-500 to-indigo-700", emoji: "🔌" },
  { keywords: ["cloth"], photoId: "1489987707025-afc232f7ea0f", gradient: "from-pink-500 to-rose-700", emoji: "🧥" },
  { keywords: ["home"], photoId: "1616486338812-3dadae4b4ace", gradient: "from-emerald-500 to-teal-700", emoji: "🏠" },
];

const DEFAULT: CategoryVisual = {
  keywords: [],
  photoId: "1441986300917-64674bd600d8",
  gradient: "from-brand-500 to-brand-700",
  emoji: "🛍️",
};

export function productVisual(product: Pick<Product, "name" | "category">): ProductVisual {
  const haystack = `${product.category?.name ?? ""} ${product.name}`.toLowerCase();
  const match =
    CATEGORY_VISUALS.find((v) => v.keywords.some((k) => haystack.includes(k))) ?? DEFAULT;
  return {
    image: `https://images.unsplash.com/photo-${match.photoId}?w=600&h=600&q=80&auto=format&fit=crop`,
    gradient: match.gradient,
    emoji: match.emoji,
  };
}
