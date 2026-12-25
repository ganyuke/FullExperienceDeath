package dev.nolostexperience;

import org.bukkit.GameMode;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.plugin.java.JavaPlugin;

public final class NoLostExperience extends JavaPlugin implements Listener {
    @Override
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
    }

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onPlayerDeath(PlayerDeathEvent event) {
        if (event.getKeepLevel() || !event.shouldDropExperience()
                || event.getEntity().getGameMode() == GameMode.SPECTATOR) {
            return;
        }
        event.setDroppedExp(event.getEntity().calculateTotalExperiencePoints());
    }
}
