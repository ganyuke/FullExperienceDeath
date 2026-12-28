package org.nextcolor.nolostexperience;

import java.lang.reflect.Method;

import org.bukkit.GameMode;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.plugin.java.JavaPlugin;

public final class NoLostExperience extends JavaPlugin implements Listener {
    private Method shouldDropExperience;

    @Override
    public void onEnable() {
        try {
            shouldDropExperience = PlayerDeathEvent.class.getMethod("shouldDropExperience");
        } catch (NoSuchMethodException ignored) {
            shouldDropExperience = null;
        }
        getServer().getPluginManager().registerEvents(this, this);
    }

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onPlayerDeath(PlayerDeathEvent event) {
        Player player = event.getEntity();
        if (event.getKeepLevel() || player.getGameMode() == GameMode.SPECTATOR || !allowsExperienceDrop(event)) {
            return;
        }
        event.setDroppedExp(Experience.total(player.getLevel(), player.getExp(), player.getExpToLevel()));
    }

    private boolean allowsExperienceDrop(PlayerDeathEvent event) {
        if (shouldDropExperience == null) {
            return true;
        }
        try {
            return (boolean) shouldDropExperience.invoke(event);
        } catch (ReflectiveOperationException exception) {
            throw new IllegalStateException("Could not read the death event's XP drop flag", exception);
        }
    }
}
