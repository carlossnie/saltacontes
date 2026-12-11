import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setConcurrency(2); // 4 cores, little free RAM; raise on a bigger machine
Config.setOverwriteOutput(true);
