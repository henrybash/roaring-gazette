import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';
import { CATEGORIES } from './lib/categories';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.{md,mdx}', base: './src/content/articles' }),
  schema: z.object({
    title: z.string(),
    author: z.string().default('JWMS Newspaper Club'),
    pubDate: z.coerce.date(),
    // One or more categories; the first is the main one shown on cards.
    // A single string (older files) is accepted and turned into a one-item list.
    category: z
      .union([z.enum(CATEGORIES), z.array(z.enum(CATEGORIES)).min(1)])
      .transform((v) => (Array.isArray(v) ? [...new Set(v)] : [v])),
    coverImage: z.string().optional(),
    excerpt: z.string().default(''),
    draft: z.boolean().default(false),
    featured: z.boolean().default(false),
  }),
});

export const collections = { articles };
