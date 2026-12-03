export const CATEGORIES = [
  'JWMS Life',
  'Current Events & Pop Culture',
  'Reviews',
  'Art & Music',
  'Advice & How-To',
  'Science, Technology, & Nature',
  'Health & Wellbeing',
  'Creative Writing',
  'Food & Recipes',
  'Opinion (Op-Ed) Pieces',
  'Comics',
  'Interviews',
  'Sports and Recreation',
  'Games',
  'The Country Series',
  'History',
] as const;

export type Category = (typeof CATEGORIES)[number];

export function categorySlug(category: string): string {
  return category
    .toLowerCase()
    .replace(/&/g, 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

import { withBase } from './url';

export function categoryUrl(category: string): string {
  return withBase(`/category/${categorySlug(category)}/`);
}

export const CATEGORY_ICONS: Record<Category, string> = {
  'JWMS Life': '🏫',
  'Current Events & Pop Culture': '📰',
  Reviews: '⭐',
  'Art & Music': '🎨',
  'Advice & How-To': '💡',
  'Science, Technology, & Nature': '🔬',
  'Health & Wellbeing': '🌱',
  'Creative Writing': '✍️',
  'Food & Recipes': '🍪',
  'Opinion (Op-Ed) Pieces': '🗣️',
  Comics: '💥',
  Interviews: '🎙️',
  'Sports and Recreation': '⚽',
  Games: '🎲',
  'The Country Series': '🌍',
  History: '📜',
};
