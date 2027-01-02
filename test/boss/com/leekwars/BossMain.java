package com.leekwars;

import java.io.*;
import java.nio.file.*;

import com.leekwars.generator.Generator;
import com.leekwars.generator.util.Util;
import com.leekwars.generator.scenario.Scenario;
import com.leekwars.generator.state.Entity;

import com.leekwars.generator.test.LocalTrophyManager;
import com.leekwars.generator.util.Json;

import leekscript.compiler.LeekScript;
import leekscript.compiler.resolver.NativeFileSystem;

/**
 * Imitation of the Fennel King fight: the generator has no mob, this class plays a scenario whose
 * second team is made of mobs. The mobs' behaviour is in LeekScript (test/boss/Graal, Fennel).
 * Reads "scenario.json output.json" lines on stdin, run from the generator folder.
 */
public class BossMain {
	/** A boss fight entity: getMobType() returns its skin. */
	public static class Mob extends Entity {
		public Mob() {}

		@Override
		public int getType() { return Entity.TYPE_MOB; }
	}

	public static void main(String[] args) throws Exception {
		Generator generator = new Generator();
		generator.setCache(false);
		LeekScript.setFileSystem(new NativeFileSystem(".", 0));
		BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
		String line;
		while ((line = in.readLine()) != null) {
			String[] parts = line.trim().split(" ");
			if (parts.length < 2) continue;
			Scenario scenario = Scenario.fromFile(new File(parts[0]));
			var skins = Json.parseObject(Util.readFile(new File(parts[0]))).get("mob_skins");   // entity id -> MOB_*
			for (var entity : scenario.entities.get(1)) {
				var skin = skins.get(String.valueOf(entity.id));
				if (skin == null) continue;
				entity.customClass = Mob.class;
				entity.skin = skin.intValue();
			}
			var outcome = generator.runScenario(scenario, null, new Main.MemoryRegisterManager(), new LocalTrophyManager());
			if (outcome.exception != null) System.err.println("Fight failed: " + parts[0] + ": " + outcome.exception);
			else Files.writeString(Path.of(parts[1]), outcome.toJson().toString());
		}
		System.exit(0);
	}
}
