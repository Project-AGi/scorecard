using UnityEngine;

/// <summary>Procedural sprite factory: all sprites generated in code.</summary>
public static class SpriteFactory
{
    static Sprite _player, _bullet, _enemyChaser, _enemyDart, _enemyWeaver, _enemyTank, _enemyShooter, _pickupHealth, _pickupScore, _particle, _enemyBullet;

    static Sprite Make(Texture2D tex, string name)
    {
        var s = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), tex.width);
        s.name = name;
        return s;
    }

    public static Sprite PlayerSprite()
    {
        if (_player == null) _player = Make(TextureFactory.Chevron(new Color(0.2f, 1f, 0.9f), 64), "Player");
        return _player;
    }

    public static Sprite BulletSprite()
    {
        if (_bullet == null) _bullet = Make(TextureFactory.Circle(new Color(1f, 0.95f, 0.4f), 32, 1f), "Bullet");
        return _bullet;
    }

    public static Sprite EnemyBulletSprite()
    {
        if (_enemyBullet == null) _enemyBullet = Make(TextureFactory.Circle(new Color(1f, 0.35f, 0.45f), 32, 1f), "EnemyBullet");
        return _enemyBullet;
    }

    public static Sprite EnemySprite(EnemyType type)
    {
        switch (type)
        {
            case EnemyType.Chaser:
                if (_enemyChaser == null) _enemyChaser = Make(TextureFactory.Square(new Color(1f, 0.45f, 0.2f), 64), "Chaser");
                return _enemyChaser;
            case EnemyType.Dart:
                if (_enemyDart == null) _enemyDart = Make(TextureFactory.Chevron(new Color(1f, 0.85f, 0.2f), 64), "Dart");
                return _enemyDart;
            case EnemyType.Weaver:
                if (_enemyWeaver == null) _enemyWeaver = Make(TextureFactory.Diamond(new Color(0.6f, 0.4f, 1f), 64), "Weaver");
                return _enemyWeaver;
            case EnemyType.Tank:
                if (_enemyTank == null) _enemyTank = Make(TextureFactory.Hexagon(new Color(0.9f, 0.2f, 0.5f), 64), "Tank");
                return _enemyTank;
            case EnemyType.Shooter:
                if (_enemyShooter == null) _enemyShooter = Make(TextureFactory.Ring(new Color(0.3f, 0.9f, 1f), 64), "Shooter");
                return _enemyShooter;
        }
        return PlayerSprite();
    }

    public static Sprite PickupSprite(bool health)
    {
        if (health)
        {
            if (_pickupHealth == null) _pickupHealth = Make(TextureFactory.Circle(new Color(0.3f, 1f, 0.5f), 48, 1f), "PickupHealth");
            return _pickupHealth;
        }
        if (_pickupScore == null) _pickupScore = Make(TextureFactory.Diamond(new Color(1f, 0.85f, 0.25f), 48), "PickupScore");
        return _pickupScore;
    }

    public static Sprite ParticleSprite()
    {
        if (_particle == null) _particle = Make(TextureFactory.Circle(new Color(1f, 1f, 1f), 32, 1f), "Particle");
        return _particle;
    }
}
