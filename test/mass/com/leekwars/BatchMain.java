package com.leekwars;

import java.io.*;

/** Runs many scenarios in one JVM: reads "scenario.json output.json" lines on stdin, prints "done <output>". */
public class BatchMain {
	public static void main(String[] args) throws Exception {
		PrintStream console = System.out;
		BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
		String line;
		while ((line = in.readLine()) != null) {
			String[] parts = line.trim().split(" ");
			if (parts.length < 2) continue;
			try (PrintStream out = new PrintStream(new FileOutputStream(parts[1]))) {
				System.setOut(out);
				try {
					Main.run(Main.parse(new String[] { parts[0] }));
				} catch (Throwable e) {
					System.err.println("batch error " + e);
				} finally {
					System.setOut(console);
				}
			}
			console.println("done " + parts[1]);
			console.flush();
		}
	}
}
