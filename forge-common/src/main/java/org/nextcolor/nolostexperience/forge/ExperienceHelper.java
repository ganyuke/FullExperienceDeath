package org.nextcolor.nolostexperience.forge;

import org.nextcolor.nolostexperience.Experience;

final class ExperienceHelper {
    private ExperienceHelper() {
    }

    static int experience(ForgeCompat compat, Object dropEvent, int vanillaDrop) {
        Object player = compat.player(dropEvent);
        if (!compat.isPlayer(player) || compat.isSpectator(player) || compat.keepsInventory(player)) {
            return vanillaDrop;
        }
        return Experience.total(compat.level(player), compat.progress(player), compat.pointsToNextLevel(player));
    }
}
