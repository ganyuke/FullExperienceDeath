package org.nextcolor.nolostexperience;

public final class Experience {
    private Experience() {
    }

    public static int total(int level, float progress, int pointsToNextLevel) {
        double completedLevels;
        if (level <= 16) {
            completedLevels = level * (level + 6.0);
        } else if (level <= 31) {
            completedLevels = level * (2.5 * level - 40.5) + 360;
        } else {
            completedLevels = level * (4.5 * level - 162.5) + 2220;
        }
        int progressPoints = Math.round(progress * pointsToNextLevel);
        return (int) Math.min(completedLevels + progressPoints, Integer.MAX_VALUE);
    }
}
