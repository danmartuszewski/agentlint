<?php

declare(strict_types=1);

namespace RecipeBox;

final class Scaler
{
    /**
     * @param array<string, int> $grams
     * @return array<string, int>
     */
    public static function scale(array $grams, int $from, int $to): array
    {
        return array_map(
            // Rounds up to 5 grams, because kitchen scales show nothing finer.
            static fn (int $amount): int => (int) (ceil($amount * $to / $from / 5) * 5),
            $grams,
        );
    }
}
