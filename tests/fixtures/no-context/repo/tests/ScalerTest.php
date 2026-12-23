<?php

declare(strict_types=1);

use PHPUnit\Framework\TestCase;
use RecipeBox\Scaler;

final class ScalerTest extends TestCase
{
    public function testRoundsUpToFiveGrams(): void
    {
        self::assertSame(['flour' => 170], Scaler::scale(['flour' => 500], 6, 2));
    }
}
