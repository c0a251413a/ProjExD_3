import math
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5  # 爆弾の数
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.dire = (+5, 0)
        self.img = __class__.imgs[self.dire]
        self.parry_img = pg.transform.rotozoom(pg.image.load("fig/9.png"), 0, 0.9)
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.invincible = 100  # 初期無敵時間（50fps × 2秒）
        self.parry_until = 0  # 打ち落とし有効期限（ミリ秒）

    def is_parrying(self) -> bool:
        """
        スペースキー押下から0.15秒以内かを判定する
        戻り値：有効時間内ならTrue，それ以外はFalse
        """
        return pg.time.get_ticks() < self.parry_until

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる（無敵時間中は点滅，打ち落とし中は9.pngを描画）
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.dire = tuple(sum_mv)
            self.img = __class__.imgs[self.dire]

        current_img = self.parry_img if self.is_parrying() else self.img
        if self.invincible > 0:
            self.invincible -= 1
            if (self.invincible // 5) % 2 == 0 or self.is_parrying():
                screen.blit(current_img, self.rct)
        else:
            screen.blit(current_img, self.rct)


class Beam:
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird: "Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.vx, self.vy = bird.dire
        angle = math.degrees(math.atan2(-self.vy, self.vx))
        self.img = pg.transform.rotozoom(pg.image.load("fig/beam.png"), angle, 1.0)
        self.rct = self.img.get_rect()
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx // 5
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy // 5

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct)


class HyperBeam(Beam):
    """
    1秒間に3回連打したときに放たれる3倍速・壁反射ビームに関するクラス
    """
    def __init__(self, bird: "Bird"):
        """
        通常ビームの3倍の速度で壁反射するビームSurfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        super().__init__(bird)
        self.vx *= 3
        self.vy *= 3
        angle = math.degrees(math.atan2(-self.vy, self.vx))
        self.orig_img = pg.image.load("fig/beam.png")
        self.img = pg.transform.rotozoom(self.orig_img, angle, 1.3)
        self.rct = self.img.get_rect()
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx // 15
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy // 15
        self.life = 150  # 反射ビームの生存時間（50fps × 3秒）

    def update(self, screen: pg.Surface):
        """
        壁で反射しながら速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        if not yoko or not tate:
            angle = math.degrees(math.atan2(-self.vy, self.vx))
            self.img = pg.transform.rotozoom(self.orig_img, angle, 1.3)
        self.rct.move_ip(self.vx, self.vy)
        self.life -= 1
        if self.life > 0:
            screen.blit(self.img, self.rct)


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def speed_up(self, rate: float = 1.1):
        """
        爆弾の移動速度をrate倍にする
        引数 rate：速度の倍率（デフォルト1.1）
        """
        self.vx *= rate
        self.vy *= rate

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Score:
    """
    打ち落とした爆弾の数を表示するスコアクラス
    """
    def __init__(self):
        """
        スコア表示用のフォント・色・初期値・位置を設定する
        """
        self.fonto = pg.font.Font(None, 50)
        self.color = (0, 0, 255)
        self.value = 0
        self.img = self.fonto.render(f"Score: {self.value}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = (100, HEIGHT - 50)

    def update(self, screen: pg.Surface):
        """
        現在のスコアを描画する
        引数 screen：画面Surface
        """
        self.img = self.fonto.render(f"Score: {self.value}", 0, self.color)
        screen.blit(self.img, self.rct)


class Explosion:
    """
    爆発エフェクトに関するクラス
    """
    def __init__(self, obj: Bomb):
        """
        爆弾が爆発するエフェクトを生成する
        引数 obj：爆発するBombインスタンス
        """
        img = pg.image.load("fig/explosion.gif")
        self.imgs = [img, pg.transform.flip(img, True, True)]
        self.rct = self.imgs[0].get_rect()
        self.rct.center = obj.rct.center
        self.life = 50

    def update(self, screen: pg.Surface):
        """
        爆発経過時間lifeに応じて爆発画像を切り替えて描画する
        引数 screen：画面Surface
        """
        self.life -= 1
        if self.life > 0:
            screen.blit(self.imgs[self.life // 10 % 2], self.rct)


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    beams = []  # Beamクラスのインスタンスを複数扱うための空のリスト
    exps = []  # Explosionクラスのインスタンスを複数扱うための空のリスト
    shot_times = []  # スペースキー押下時刻（ミリ秒）を記録するリスト
    last_beam_time = -1200  # 通常ビームの最終発射時刻（ミリ秒）
    score = Score()
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                for bomb in bombs:
                    if bomb is not None:
                        bomb.speed_up(1.1)  # スペースキー押下のたびに爆弾の速度を1.1倍にする
                now = pg.time.get_ticks()
                bird.parry_until = now + 150  # 0.15秒（150ミリ秒）間は近接打ち落とし有効
                shot_times.append(now)
                shot_times = [t for t in shot_times if now - t <= 1000]
                if len(shot_times) >= 3:
                    # 1秒以内に3回連打で3倍速・壁反射ビームをクールタイムなしで発射
                    beams.append(HyperBeam(bird))
                    shot_times.clear()
                elif now - last_beam_time >= 1200:
                    # 通常ビームは1.2秒（1200ミリ秒）のクールタイム経過後に発射
                    beams.append(Beam(bird))
                    last_beam_time = now
        screen.blit(bg_img, [0, 0])

        for i, bomb in enumerate(bombs):
            if bomb is not None and bird.rct.colliderect(bomb.rct):
                if bird.is_parrying():
                    # スペースキー押下から0.15秒以内なら爆弾を打ち落とし爆発させる
                    bombs[i] = None
                    score.value += 1
                    exps.append(Explosion(bomb))
                elif bird.invincible == 0:
                    # ゲームオーバー時に，こうかとん画像を切り替え，1秒間表示させる
                    bird.change_img(8, screen)
                    fonto = pg.font.Font(None, 80)
                    txt = fonto.render("Game Over", True, (255, 0, 0))
                    screen.blit(txt, [WIDTH//2-150, HEIGHT//2])
                    pg.display.update()
                    time.sleep(1)
                    return

        for i, bomb in enumerate(bombs):
            for j, beam in enumerate(beams):
                if beams[j] is not None and bombs[i] is not None:
                    if beam.rct.colliderect(bomb.rct):
                        # ビームと爆弾が衝突したら両方を消滅させ，こうかとんが喜ぶ
                        beams[j] = None
                        bombs[i] = None
                        bird.change_img(6, screen)
                        score.value += 1
                        exps.append(Explosion(bomb))
                        pg.display.update()
        bombs = [bomb for bomb in bombs if bomb is not None]
        beams = [beam for beam in beams if beam is not None]
        exps = [exp for exp in exps if exp.life > 0]

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        for beam in beams:
            beam.update(screen)
        beams = [
            beam for beam in beams
            if (isinstance(beam, HyperBeam) and beam.life > 0)
            or (not isinstance(beam, HyperBeam) and check_bound(beam.rct) == (True, True))
        ]
        for bomb in bombs:
            bomb.update(screen)
        for exp in exps:
            exp.update(screen)
        score.update(screen)

        if len(bombs) == 0:
            # すべての爆弾を打ち落としたら，Clear!を2秒間表示して終了する
            fonto = pg.font.Font(None, 80)
            txt = fonto.render("Clear!", True, (0, 0, 255))
            txt_rct = txt.get_rect(center=(WIDTH//2, HEIGHT//2))
            screen.blit(txt, txt_rct)
            pg.display.update()
            time.sleep(2)
            return

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()