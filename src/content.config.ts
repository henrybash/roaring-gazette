import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';
import { CATEGORIES } from './lib/categories';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.{md,mdx}', base: './src/content/articles' }),
  schema: z.object({
    title: z.string(),
    author: z.string().default('JWMS Newspaper Club'),
    pubDate: z.coerce.date(),
    category: z.enum(CATEGORIES),
    coverImage: z.string().optional(),
    excerpt: z.string().default(''),
    draft: z.boolean().default(false),
    featured: z.boolean().default(false),
  }),
});

export const collections = { articles };
